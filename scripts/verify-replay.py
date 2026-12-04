#!/usr/bin/env python3
"""Verify the running 15-second Compose replay through the public API."""
import argparse
import json
import subprocess
import time
from datetime import datetime
from urllib.request import urlopen


def verify(api, project):
    compose = ("docker", "compose", "--env-file", ".env.example", "-p", project, "-f", "compose.yaml",
               "-f", "compose.rtsp.yaml", "-f", "compose.replay.yaml")

    def wait_for(predicate):
        deadline = time.monotonic() + 90
        while time.monotonic() < deadline:
            with urlopen(api, timeout=8) as response:
                raw = response.read()
            assert all(value not in raw for value in (b"rtsp://", b"plateNumber", b"reservationId", b"data:image"))
            items = json.loads(raw)
            assert items and all(row["sourceMode"] == "rtsp_replay" for row in items)
            if predicate(items):
                return items
            time.sleep(0.35)
        raise TimeoutError("The public feed did not reach the requested replay state")

    def timestamp(items):
        return datetime.fromisoformat(items[0]["publishedAt"])

    for service in ("replay-server", "replay-publisher"):
        container = subprocess.check_output([*compose, "ps", "-q", service], text=True).strip()
        settings = json.loads(subprocess.check_output(["docker", "inspect", container]))[0]
        assert not settings["HostConfig"]["PortBindings"], service

    rows = wait_for(lambda items: any(row["occupancy"] == "occupied" for row in items))
    previous = timestamp(rows)
    deltas = []
    for _ in range(3):
        newer = timestamp(wait_for(lambda items: timestamp(items) > previous))
        deltas.append(round((newer - previous).total_seconds(), 3))
        previous = newer
    assert all(14.5 <= delta <= 15.5 for delta in deltas), deltas
    print(f"PASS occupied inferred from RTSP and three publication intervals: {deltas}", flush=True)

    subprocess.run([*compose, "stop", "replay-publisher"], check=True)
    try:
        offline = wait_for(lambda items: items[0]["connectionStatus"] == "reconnecting" and
                           items[0]["processingStatus"] == "disconnected")
        assert all(row["occupancy"] == "unknown" and row["observedAt"] is None for row in offline)
    finally:
        subprocess.run([*compose, "start", "replay-publisher"], check=True)
    recovered = wait_for(lambda items: items[0]["processingStatus"] == "ok" and items[0]["observedAt"])
    assert timestamp(recovered) > timestamp(offline)
    print("PASS disconnected Unknown, fresh recovery, no raw stream ports and no private fields in public API")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--api", default="http://localhost:5015/api/occupancy")
    parser.add_argument("--project", default="smartparking-s5-win")
    args = parser.parse_args()
    verify(args.api, args.project)
