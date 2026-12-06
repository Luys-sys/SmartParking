#!/usr/bin/env python3
"""Compare the private viewer, edge files and the SQL-backed public feed."""
import argparse
import base64
import importlib
import json
import time
from datetime import datetime
from pathlib import Path
from urllib.request import urlopen

from jsonschema import Draft202012Validator, FormatChecker

read_packet = importlib.import_module("local-vision-demo").read_packet
ROOT = Path(__file__).resolve().parents[1]


def validator(name):
    return Draft202012Validator(json.loads((ROOT / "edge" / name).read_text()), format_checker=FormatChecker())


def verify(project, directory, api, target_count, expect_geographic_points):
    json_schema = validator("occupancy.schema.json")
    geo_schema = validator("occupancy.geojson.schema.json")
    stamps = []
    last_states = {}
    transition = None
    mask_count = 0
    deadline = time.monotonic() + 15 * (target_count + 5)
    while time.monotonic() < deadline and (len(stamps) < target_count or transition is None):
        packet = read_packet(project)
        if not packet:
            time.sleep(0.5)
            continue
        rows = packet["rows"]
        published = datetime.fromisoformat(rows[0]["publishedAt"])
        if stamps and published <= stamps[-1]:
            time.sleep(0.5)
            continue
        json_schema.validate(rows)
        with urlopen(api + "/occupancy", timeout=8) as response:
            public = json.load(response)
        if not public or datetime.fromisoformat(public[0]["publishedAt"]) != published:
            time.sleep(0.5)
            continue
        assert len(public) == len(rows)
        json_schema.validate(public)
        with urlopen(api + "/occupancy/geojson", timeout=8) as response:
            public_geo = json.load(response)
        file_geo = json.loads((directory / "occupancy.geojson").read_text(encoding="utf-8"))
        for collection in (public_geo, file_geo):
            geo_schema.validate(collection)
            locations = {row["slotId"]: row["location"] for row in rows if row["location"] is not None}
            if expect_geographic_points:
                assert locations and len(collection["features"]) == len(locations)
            for feature in collection["features"]:
                attributes = feature["properties"]
                point = locations[attributes["slotId"]]
                assert feature["geometry"]["coordinates"] == [point["longitude"], point["latitude"]]
                assert attributes["coordinateKind"] == point.get("kind", "unspecified")
        assert sorted(path.name for path in directory.iterdir() if not path.name.startswith(".pending-")) == [
            "occupancy.geojson", "occupancy.json", "parking-map.svg",
        ]
        for edge, app in zip(rows, public, strict=True):
            for key in ("frameId", "slotId", "cameraId", "occupancy", "processingStatus"):
                assert edge.get(key) == app.get(key), (key, edge.get(key), app.get(key))
            assert edge.get("frameId") == rows[0].get("frameId")
            if edge["observedAt"] is not None:
                assert datetime.fromisoformat(edge["observedAt"]) == datetime.fromisoformat(app["observedAt"])
            state = edge["occupancy"]
            earlier = last_states.get(edge["slotId"])
            if earlier and {earlier[0], state} == {"free", "occupied"} and transition is None:
                transition = (edge["slotId"], earlier[0], state, earlier[1], edge["frameId"])
            if state != "unknown":
                last_states[edge["slotId"]] = (state, edge["frameId"])
        assert base64.b64decode(packet["png"]).startswith(b"\x89PNG\r\n\x1a\n")
        mask_count += packet["faceMasks"] + packet["plateMasks"] + packet["fixedMasks"]
        stamps.append(published)
        print(published.isoformat(), rows[0].get("frameId"), [row["occupancy"] for row in rows], flush=True)

    assert len(stamps) >= target_count and transition, (len(stamps), transition)
    deltas = [round((right - left).total_seconds(), 3) for left, right in zip(stamps, stamps[1:])]
    assert all(14.5 < gap < 15.5 for gap in deltas), deltas
    print("PASS matched frame IDs, captured timestamps, states, PNG and public schemas")
    print("Cadence seconds:", deltas)
    print("Vehicle state transition, slot, before/after states, before/after frame IDs:", transition)
    print("Privacy masks applied across sampled publications:", mask_count)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--project", default="smartparking-s5-win")
    parser.add_argument("--api", default="http://127.0.0.1:5015/api")
    parser.add_argument("--updates", type=int, default=5)
    parser.add_argument("--expect-geographic-points", action="store_true")
    args = parser.parse_args()
    verify(args.project, args.directory, args.api, args.updates, args.expect_geographic_points)
