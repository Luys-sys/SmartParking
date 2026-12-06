#!/usr/bin/env python3
"""Exercise a disposable SQL-backed API configured with an empty fixture path."""
import argparse
import base64
import hashlib
import hmac
import os
import json
import secrets
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


def verify(base, snapshot):
    def request(path, status=200, body=None, method=None, token=None):
        headers = {"Content-Type": "application/json"} if body is not None else {}
        if token:
            headers["Authorization"] = f"Bearer {token}"
        data = json.dumps(body).encode() if body is not None else None
        try:
            response = urlopen(Request(base + path, data, headers, method=method), timeout=20)
        except HTTPError as error:
            response = error
        with response:
            expected = (status,) if isinstance(status, int) else status
            assert response.code in expected, f"{method or ('POST' if body else 'GET')} {path}: {response.code}"
            content = response.read()
            result = json.loads(content) if content and "json" in response.headers.get_content_type() else None
            return result, response.headers

    request("/parkinglots", 401)
    request("/test/users-count", 401)
    request("/occupancy", 503)
    fixture = secrets.token_hex(5)
    password = secrets.token_urlsafe(20)

    def payload_for(name, role):
        return {"fullName": f"S5 Test {name}", "email": f"{fixture}-{name}@example.invalid",
                "password": password, "role": role}

    blocked = payload_for("blocked", "admin")
    request("/auth/register", 400, blocked)
    request("/auth/register", 400, {**blocked, "role": "driver", "fullName": "a" * 101})
    request("/auth/register", 400, {**blocked, "role": "driver", "password": "я" * 37})
    request("/auth/register", 413, {**blocked, "fullName": "a" * 10000})
    request("/auth/login", 401, {"email": blocked["email"], "password": password})
    users = {}
    tokens = {}
    for name, role in (("provider", "provider"), ("provider2", "provider"),
                       ("driver", "driver"), ("driver2", "driver")):
        payload = payload_for(name, role)
        registered = request("/auth/register", body=payload)[0]["user"]
        login, headers = request("/auth/login", body={"email": payload["email"], "password": password})
        assert login["user"] == registered
        assert set(login["user"]) == {"userId", "fullName", "email", "role"}
        assert "no-store" in headers["Cache-Control"]
        assert datetime.fromisoformat(login["expiresAt"]) > datetime.now(timezone.utc)
        users[name] = registered["userId"]
        tokens[name] = login["accessToken"]
    duplicate = payload_for("driver", "driver")
    request("/auth/register", 400, duplicate)
    request("/auth/login", 401, {"email": duplicate["email"], "password": "wrong password"})
    request("/test/users-count", 403, token=tokens["driver"])
    request("/test/users-count", 403, token=tokens["provider"])

    def b64(data):
        return base64.urlsafe_b64encode(data).decode().rstrip("=")

    header, claims, signature = tokens["driver"].split(".")
    token_claims = json.loads(base64.urlsafe_b64decode(claims + "=" * (-len(claims) % 4)))
    assert token_claims["sub"] == str(users["driver"])
    assert token_claims["role"] == "driver"
    assert not ({"email", "name", "fullName", "phone", "password"} & token_claims.keys())
    changed = b64(json.dumps({**token_claims, "role": "admin"}).encode())
    request("/test/users-count", 401, token=f"{header}.{changed}.{signature}")
    request("/parkinglots", 401, token="not-a-valid-token")
    if "Jwt__SigningKey" in os.environ:
        key = base64.b64decode(os.environ["Jwt__SigningKey"])

        def sign(values):
            message = f"{header}.{b64(json.dumps(values).encode())}"
            return f"{message}.{b64(hmac.digest(key, message.encode(), hashlib.sha256))}"

        now = int(datetime.now(timezone.utc).timestamp())
        expired = sign({**token_claims, "nbf": now - 120, "exp": now - 60})
        request("/parkinglots", 401, token=expired)
        request("/parkinglots", 401, token=sign({**token_claims, "iss": "unrelated-issuer"}))
        request("/parkinglots", 401, token=sign({**token_claims, "aud": "unrelated-client"}))
        print("PASS JWT expiry, issuer and audience rejection with a disposable test signer")
    print("PASS registration, bounded inputs, login, role restrictions and token tamper rejection")

    lot = {"lotName": "S5 test lot", "address": "Campus demo", "totalSpaces": 2}
    request("/parkinglots", 401, lot)
    request("/parkinglots", 403, lot, token=tokens["driver"])
    request("/parkinglots", 403, {**lot, "providerId": users["provider2"]}, token=tokens["provider"])
    request("/parkinglots", 400, {**lot, "totalSpaces": 1001}, token=tokens["provider"])
    result = request("/parkinglots", body=lot, token=tokens["provider"])[0]
    lot_id = result["parkingLot"]["lotId"]
    assert result["createdSlots"] == 2 and result["parkingLot"]["providerId"] == users["provider"]
    lot = {**lot, "lotName": "S5 demonstration lot", "totalSpaces": 3}
    request(f"/parkinglots/{lot_id}", 404, lot, "PUT", tokens["provider2"])
    request(f"/parkinglots/{lot_id}", 403, {**lot, "providerId": users["provider"]}, "PUT", tokens["provider2"])
    updated = request(f"/parkinglots/{lot_id}", body=lot, method="PUT", token=tokens["provider"])[0]
    assert updated["lotName"] == lot["lotName"] and updated["totalSpaces"] == 3
    assert any(row["lotId"] == lot_id for row in request("/parkinglots", token=tokens["driver"])[0])
    own_lots = f"/parkinglots/provider/{users['provider']}"
    assert any(row["lotId"] == lot_id for row in request(own_lots, token=tokens["provider"])[0])
    request(own_lots, 403, token=tokens["provider2"])
    request(own_lots, 403, token=tokens["driver"])
    request(f"/parkinglots/{lot_id}", 404, method="DELETE", token=tokens["provider2"])
    request(f"/parkinglots/{lot_id}?providerId={users['provider']}", 403,
            method="DELETE", token=tokens["provider2"])

    spare = request("/parkinglots", body=lot, token=tokens["provider"])[0]["parkingLot"]["lotId"]
    reduced = request(f"/parkinglots/{spare}", body={**lot, "totalSpaces": 1}, method="PUT",
                      token=tokens["provider"])[0]
    assert reduced["totalSpaces"] == 1
    request(f"/parkinglots/{spare}?providerId={users['provider']}", 204, method="DELETE",
            token=tokens["provider"])
    assert all(row["lotId"] != spare for row in request(own_lots, token=tokens["provider"])[0])
    print("PASS authenticated lot inventory, provider ownership, resize and deletion of an unused lot")

    vehicle = {"plateNumber": f"S5{fixture}", "model": "Test car", "color": "Blue"}
    request("/vehicles", 401, vehicle)
    request("/vehicles", 403, {**vehicle, "userId": users["driver2"]}, token=tokens["driver"])
    assignment = request("/vehicles", body=vehicle, token=tokens["driver"])[0]["assignmentId"]
    duplicate, _ = request("/vehicles", 400, vehicle, token=tokens["driver"])
    foreign, _ = request("/vehicles", 400, {**vehicle, "model": "foreign input"}, token=tokens["driver2"])
    assert duplicate == foreign == {"message": "Vehicle could not be assigned."}
    own_vehicles = f"/vehicles/user/{users['driver']}"
    assert request(own_vehicles, token=tokens["driver"])[0][0]["assignmentId"] == assignment
    request(own_vehicles, 403, token=tokens["driver2"])
    assert request(f"/vehicles/user/{users['driver2']}", token=tokens["driver2"])[0] == []

    start = datetime.now(timezone.utc).replace(microsecond=0) + timedelta(days=1)
    reservation = {"assignmentId": assignment, "lotId": lot_id,
                   "startTime": start.isoformat(), "endTime": (start + timedelta(hours=1)).isoformat()}
    own_reservations = f"/reservations/user/{users['driver']}"
    request(own_reservations, 401)
    request(own_reservations, 403, token=tokens["driver2"])
    request("/reservations", 404, reservation, token=tokens["driver2"])
    request("/reservations", 400, {**reservation, "endTime": reservation["startTime"]}, token=tokens["driver"])
    request("/reservations", 400, {**reservation, "startTime": None}, token=tokens["driver"])
    request("/reservations", 400, {**reservation, "startTime": "2000-01-01T00:00:00Z"}, token=tokens["driver"])
    with ThreadPoolExecutor(max_workers=4) as pool:
        outcomes = list(pool.map(lambda _: request("/reservations", (200, 400), reservation,
                                                   token=tokens["driver"])[0], range(4)))
    reserved = sorted(row["slotId"] for row in outcomes if "slotId" in row)
    assert len(reserved) == len(set(reserved)) == 3
    request("/reservations", 400, reservation, token=tokens["driver"])
    previous = request(own_reservations, token=tokens["driver"])[0]
    assert len(previous) == 3 and all(row["startTime"].endswith("Z") for row in previous)
    request(f"/parkinglots/{lot_id}", 409, {**lot, "totalSpaces": 2}, "PUT", tokens["provider"])
    assert any(row["totalSpaces"] == 3 for row in request(own_lots, token=tokens["provider"])[0]
               if row["lotId"] == lot_id)
    request(f"/parkinglots/{lot_id}", 409, method="DELETE", token=tokens["provider"])
    print("PASS self-only vehicles/reservations, foreign plate denial, concurrent reservation capacity and history protection")

    def reservation_map(first, last):
        params = urlencode({"startTime": first.isoformat(), "endTime": last.isoformat()})
        return f"/reservations/map/{lot_id}?{params}"

    map_url = reservation_map(start, start + timedelta(hours=1))
    request(map_url, 401)
    own_map, headers = request(map_url, token=tokens["driver"])
    assert own_map == [{"slotId": slot_id, "reservedByYou": True} for slot_id in reserved]
    assert "no-store" in headers["Cache-Control"]
    for name in ("driver2", "provider"):
        other_map, _ = request(map_url, token=tokens[name])
        assert other_map == [{"slotId": slot_id, "reservedByYou": False} for slot_id in reserved]
    for first, last in ((start - timedelta(hours=1), start),
                        (start + timedelta(hours=1), start + timedelta(hours=2))):
        assert request(reservation_map(first, last), token=tokens["driver"])[0] == []
    request(reservation_map(start, start), 400, token=tokens["driver"])
    request(reservation_map(start, start + timedelta(days=32)), 400, token=tokens["driver"])
    request(f"/reservations/map/{lot_id}", 400, token=tokens["driver"])
    print("PASS authenticated reservation map, private fields excluded, ownership marker and exact window boundaries")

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
    assert request(own_reservations, token=tokens["driver"])[0] == previous
    print("PASS typed public snapshot, SQL ID filtering, GeoJSON, privacy allowlist and reservation separation")

    inventory = f"/parkinglots/{lot_id}/slots"
    request(inventory, 401)
    first_slot = request(inventory, token=tokens["driver"])[0][0]
    assert set(first_slot) == {"slotId", "slotNumber", "floorLevel", "slotType", "bookable"}
    revision = {"slotNumber": "Bay-A", "floorLevel": 0, "slotType": "electric", "bookable": True}
    request(inventory, 403, revision, token=tokens["driver"])
    request(inventory, 404, revision, token=tokens["provider2"])
    original_id = first_slot["slotId"]
    renamed, _ = request(f"{inventory}/{original_id}", body=revision, method="PUT", token=tokens["provider"])
    assert renamed["slotId"] == original_id and renamed["slotNumber"] == "Bay-A"
    retained = request(own_reservations, token=tokens["driver"])[0]
    assert next(row for row in retained if row["slotId"] == original_id)["slotNumber"] == "Bay-A"
    request(f"{inventory}/{original_id}", 409, {**revision, "bookable": False}, "PUT", tokens["provider"])
    request(inventory, 409, revision, token=tokens["provider"])
    new_slot, _ = request(inventory, body={**revision, "slotNumber": "Bay-B"}, token=tokens["provider"])
    target = {**reservation, "slotId": new_slot["slotId"]}
    assert len(request(inventory, token=tokens["driver"])[0]) == 4
    assert next(item for item in request(own_lots, token=tokens["provider"])[0] if item["lotId"] == lot_id)["totalSpaces"] == 4
    request("/reservations", 404, {**target, "slotId": 2147483647}, token=tokens["driver"])
    request(f"{inventory}/{target['slotId']}", body={**revision, "slotNumber": "Bay-B", "bookable": False},
            method="PUT", token=tokens["provider"])
    request("/reservations", 409, target, token=tokens["driver"])
    request(f"{inventory}/{target['slotId']}", body={**revision, "slotNumber": "Bay-B"},
            method="PUT", token=tokens["provider"])
    with ThreadPoolExecutor(max_workers=3) as pool:
        outcomes = list(pool.map(lambda _: request("/reservations", (200, 409), target,
                                                   token=tokens["driver"])[0], range(3)))
    assert [row["slotId"] for row in outcomes if "slotId" in row] == [target["slotId"]]
    print("PASS slot inventory, protected edits, retained IDs, out-of-service policy and targeted concurrency")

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
    # Invalid payloads exercise the credential endpoint limiter without expensive password checks.
    for _ in range(31):
        _, headers = request("/auth/login", (400, 429), {"email": "invalid", "password": "test"})
        if "application/problem+json" not in headers.get_content_type():
            request("/auth/register", 429, {"email": "invalid"})
            break
    else:
        raise AssertionError("credential endpoint did not rate-limit")
    print("PASS shared credential endpoint rate limiting")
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
