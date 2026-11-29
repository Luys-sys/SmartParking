#!/usr/bin/env python3
"""Exercise a disposable SQL-backed API configured with an empty fixture path."""
import argparse
import json
import secrets
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen


def verify(base, snapshot):
    def request(path, status=200, body=None, method=None):
        headers = {"Content-Type": "application/json"} if body is not None else {}
        data = json.dumps(body).encode() if body is not None else None
        try:
            response = urlopen(Request(base + path, data, headers, method=method), timeout=20)
        except HTTPError as error:
            response = error
        with response:
            assert response.code == status, f"{method or ('POST' if body else 'GET')} {path}: {response.code}"
            content = response.read()
            return (json.loads(content) if content else None), response.headers

    assert request("/test/users-count")[0]["usersCount"] >= 0
    request("/occupancy", 503)
    fixture = secrets.token_hex(5)
    password = secrets.token_urlsafe(20)
    users = {}
    for role in ("provider", "driver"):
        email = f"{fixture}-{role}@example.invalid"
        payload = {"fullName": f"S5 Test {role}", "email": email, "password": password, "role": role}
        registered = request("/auth/register", body=payload)[0]["user"]
        request("/auth/register", 400, payload)
        assert request("/auth/login", body={"email": email, "password": password})[0]["user"] == registered
        request("/auth/login", 401, {"email": email, "password": "incorrect"})
        users[role] = registered["userId"]
    print("PASS SQL connectivity, registration, duplicate rejection, login and password rejection")

    lot = {"lotName": "S5 test lot", "address": "Campus demo", "totalSpaces": 3, "providerId": users["provider"]}
    result = request("/parkinglots", body=lot)[0]
    lot_id = result["parkingLot"]["lotId"]
    assert result["createdSlots"] == 3
    lot["lotName"] = "S5 demonstration lot"
    lot["lotId"] = lot_id
    assert request(f"/parkinglots/{lot_id}", body=lot, method="PUT")[0]["lotName"] == lot["lotName"]
    assert any(row["lotId"] == lot_id for row in request("/parkinglots")[0])
    assert any(row["lotId"] == lot_id for row in request(f"/parkinglots/provider/{users['provider']}")[0])

    vehicle = {"userId": users["driver"], "plateNumber": f"S5{fixture}", "model": "Test car", "color": "Blue"}
    assignment = request("/vehicles", body=vehicle)[0]["assignmentId"]
    request("/vehicles", 400, vehicle)
    assert request(f"/vehicles/user/{users['driver']}")[0][0]["assignmentId"] == assignment
    start = datetime.now(timezone.utc) + timedelta(days=1)
    reservation = {"assignmentId": assignment, "lotId": lot_id,
                   "startTime": start.isoformat(), "endTime": (start + timedelta(hours=1)).isoformat()}
    reserved = [request("/reservations", body=reservation)[0]["slotId"] for _ in range(3)]
    assert len(set(reserved)) == 3
    request("/reservations", 400, reservation)
    previous = request(f"/reservations/user/{users['driver']}")[0]
    assert len(previous) == 3
    print("PASS parking lot create/list/update, vehicle create/list and reservation overlap/capacity/history")

    config = json.loads((Path(__file__).resolve().parents[1] / "edge/config/demo.json").read_text())

    def publish(observed, when, expires):
        items = [
            {
                "schemaVersion": 1, "cameraId": "fixture", "lotId": lot_id, "slotId": slot_id,
                "pixelPolygon": slot["polygon"], "frameSize": config["frameSize"],
                "vehicleSpace": slot["vehicleSpace"], "location": slot["location"],
                "occupancy": "free" if index == 0 else "occupied",
                "confidence": None if index == 0 else 0.85,
                "observedAt": observed.isoformat(), "publishedAt": when.isoformat(),
                "expiresAt": expires.isoformat(), "freshness": "fresh", "processingStatus": "ok",
                "connectionStatus": "connected", "sourceMode": "video",
            }
            for index, (slot_id, slot) in enumerate(zip(reserved[:2] + [2147483647], config["slots"]))
        ]
        write_snapshot(items)
        return items

    def write_snapshot(items):
        staged = snapshot.with_suffix(".pending")
        staged.write_text(json.dumps(items), encoding="utf-8")
        staged.replace(snapshot)

    now = datetime.now(timezone.utc)
    items = publish(now, now, now + timedelta(seconds=30))
    result, headers = request(f"/occupancy?lotId={lot_id}")
    assert [row["slotId"] for row in result] == reserved[:2]
    assert [row["occupancy"] for row in result] == ["free", "occupied"]
    assert "no-store" in headers["Cache-Control"]
    assert all(row.keys() == items[0].keys() for row in result)
    geo, headers = request("/occupancy/geojson")
    assert headers.get_content_type() == "application/geo+json"
    assert geo["type"] == "FeatureCollection" and len(geo["features"]) == 2
    assert geo["features"][0]["geometry"]["coordinates"] == [-0.12782, 51.50741]
    assert request(f"/occupancy?lotId={lot_id + 1}")[0] == []
    request("/occupancy?lotId=0", 400)
    assert request(f"/reservations/user/{users['driver']}")[0] == previous
    print("PASS typed public snapshot, SQL ID filtering, GeoJSON, privacy allowlist and reservation separation")

    items[0]["rtspUrl"] = "unexpected"
    write_snapshot(items)
    request("/occupancy", 503)
    publish(now - timedelta(seconds=90), now - timedelta(seconds=85), now + timedelta(seconds=10))
    result = request("/occupancy")[0]
    assert all(row["occupancy"] == "unknown" and row["confidence"] is None
               and row["processingStatus"] == "stale" and row["connectionStatus"] == "unknown"
               for row in result)
    publish(now - timedelta(seconds=40), now, now - timedelta(seconds=10))
    result = request("/occupancy")[0]
    assert all(row["occupancy"] == "unknown" and row["confidence"] is None
               and row["processingStatus"] == "stale" and row["connectionStatus"] == "connected"
               for row in result)
    print("PASS invalid snapshot rejection and separate publication/observation expiry")
    print(f"Disposable SQL fixture lot ID: {lot_id}; slots: {reserved}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", default="http://localhost:5016/api")
    parser.add_argument("--snapshot", required=True, type=Path)
    args = parser.parse_args()
    if args.snapshot.exists() or args.snapshot.with_suffix(".pending").exists():
        parser.error("Fixture files must not exist before the test")
    args.snapshot.parent.mkdir(parents=True, exist_ok=True)
    try:
        verify(args.base.rstrip("/"), args.snapshot)
    finally:
        args.snapshot.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
