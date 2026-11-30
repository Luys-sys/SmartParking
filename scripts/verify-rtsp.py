#!/usr/bin/env python3
"""Use FFmpeg and a disposable loopback MediaMTX instance to verify edge RTSP recovery."""
import argparse
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def stop(process):
    if process is not None and process.poll() is None:
        process.terminate()
        try:
            process.wait(timeout=8)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()


def wait_for(snapshot, connection, processing, publisher=None):
    deadline = time.monotonic() + 35
    while time.monotonic() < deadline:
        if publisher is not None and publisher.poll() is not None:
            raise RuntimeError("The disposable test publisher exited before the expected state")
        try:
            rows = json.loads(snapshot.read_text())
            if rows[0]["connectionStatus"] == connection and rows[0]["processingStatus"] == processing:
                return rows
        except FileNotFoundError:
            pass
        time.sleep(0.25)
    raise RuntimeError(f"Never saw {connection}/{processing}")


def verify(directory, port):
    local = f"127.0.0.1:{port}/s5-verification"
    source = directory / "source.private"
    source.write_text(f"rtsp://s5_test_user:s5_test_password@{local}")
    source.chmod(0o600)
    public = directory / "public"
    snapshot = public / "occupancy.json"
    environment = dict(os.environ, PYTHONPATH=str(ROOT / "edge"), PARKING_SOURCE_FILE=str(source),
                       PARKING_OUTPUT=str(public), PARKING_PUBLISH_SECONDS="2", PARKING_STALE_SECONDS="12")
    stream = [
        "ffmpeg", "-nostdin", "-loglevel", "error", "-re", "-stream_loop", "-1",
        "-i", "work/s5/assets/car-detection.mp4", "-c:v", "libx264", "-preset", "ultrafast",
        "-tune", "zerolatency", "-threads", "1", "-g", "12", "-an", "-f", "rtsp",
        "-rtsp_transport", "tcp", f"rtsp://{local}",
    ]
    publisher = None
    with (directory / "edge.log").open("w+") as log:
        edge = subprocess.Popen([sys.executable, "-m", "parking_edge"], cwd=ROOT,
                                env=environment, stdout=log, stderr=log)

        def start_stream():
            return subprocess.Popen(stream, cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

        try:
            offline = wait_for(snapshot, "reconnecting", "disconnected")
            assert all(row["occupancy"] == "unknown" and row["observedAt"] is None for row in offline)
            publisher = start_stream()
            first = wait_for(snapshot, "connected", "ok", publisher)
            assert all(row["sourceMode"] == "rtsp" and row["observedAt"] is not None for row in first)
            stop(publisher)
            offline = wait_for(snapshot, "reconnecting", "disconnected")
            assert all(row["occupancy"] == "unknown" for row in offline)
            publisher = start_stream()
            second = wait_for(snapshot, "connected", "ok", publisher)
            assert second[0]["observedAt"] > first[0]["observedAt"]
        finally:
            stop(publisher)
            stop(edge)

        log.seek(0)
        public_content = log.read() + "".join(file.read_text() for file in public.iterdir())
        for sensitive in ("s5_test_user", "s5_test_password", "rtsp://"):
            assert sensitive not in public_content, "Sensitive source data in public files or logs"
    print("PASS RTSP connected, disconnected and recovered with fresh observations")
    print("PASS dummy credentials and source URL absent from outputs and logs")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=18554)
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error("Port must be between 1 and 65535")
    work = ROOT / "work/s5"
    work.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="rtsp-test-", dir=work) as directory:
        verify(Path(directory), args.port)


if __name__ == "__main__":
    main()
