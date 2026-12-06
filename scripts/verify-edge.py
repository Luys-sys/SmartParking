#!/usr/bin/env python3
"""Verify the public files and cadence of a running edge service."""
import argparse
import json
import time
import xml.etree.ElementTree as ET
from datetime import datetime
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker


def read_snapshot(directory):
    try:
        return json.loads((directory / "occupancy.json").read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None


def verify(directory, interval, updates, demo_cycle=False):
    schema = Path(__file__).resolve().parents[1] / "edge/occupancy.schema.json"
    validator = Draft202012Validator(json.loads(schema.read_text()), format_checker=FormatChecker())
    deadline = time.monotonic() + (updates + 1) * interval + 10
    timestamps = []
    states = set()
    observed_invalid_frame = False
    while time.monotonic() < deadline and len(timestamps) < updates:
        items = read_snapshot(directory)
        if items:
            timestamp = datetime.fromisoformat(items[0]["publishedAt"])
            if not timestamps or timestamp > timestamps[-1]:
                validator.validate(items)
                timestamps.append(timestamp)
                states.update(row["occupancy"] for row in items if row["processingStatus"] == "ok")
                observed_invalid_frame |= all(
                    row["occupancy"] == "unknown" and row["processingStatus"] == "invalid_frame"
                    for row in items
                )
        time.sleep(0.2)
    assert len(timestamps) == updates, f"Only {len(timestamps)} publications observed"
    elapsed = [(right - left).total_seconds() for left, right in zip(timestamps, timestamps[1:])]
    assert all(abs(seconds - interval) < 0.75 for seconds in elapsed), elapsed
    assert "free" in states, "No successfully processed free observations"
    if demo_cycle:
        assert "occupied" in states, "No inferred occupied spaces during the recorded hold"
        assert observed_invalid_frame, "No unknown result during the deliberately low-signal interval"
    assert {path.name for path in directory.iterdir() if not path.name.startswith(".pending-")} == {
        "occupancy.json", "occupancy.geojson", "parking-map.svg",
    }
    feature_collection = json.loads((directory / "occupancy.geojson").read_text(encoding="utf-8"))
    geo_schema = schema.with_name("occupancy.geojson.schema.json")
    Draft202012Validator(json.loads(geo_schema.read_text()), format_checker=FormatChecker()).validate(feature_collection)
    assert len(feature_collection["features"]) == sum(row["location"] is not None for row in items)
    svg = ET.parse(directory / "parking-map.svg")
    ns = {"s": "http://www.w3.org/2000/svg"}
    assert len(svg.findall(".//s:polygon", ns)) == len(items)
    assert not svg.findall(".//s:image", ns)
    print("PASS schema, cadence and geometry-only outputs")
    print("Publication gaps in seconds:", [round(seconds, 3) for seconds in elapsed])
    print("Inferred states observed:", ", ".join(sorted(states)))
    if demo_cycle:
        print("PASS the deliberately low-signal interval yielded invalid-frame unknown")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--interval", type=float, default=15)
    parser.add_argument("--updates", type=int, default=3)
    parser.add_argument("--demo-cycle", action="store_true",
                        help="require occupied and low-signal unknown in addition to free")
    args = parser.parse_args()
    if args.interval <= 0 or args.updates < 2:
        parser.error("Use a positive interval and at least two updates")
    verify(args.directory, args.interval, args.updates, args.demo_cycle)


if __name__ == "__main__":
    main()
