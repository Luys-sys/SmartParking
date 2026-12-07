import json
import logging
import os
import signal
import sys
import threading
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from .capture import Capture
from .config import load_camera, seconds, source_settings
from .cron import run_cron
from .preview import PATH as PREVIEW_PATH, write_preview
from .preview_http import start_bridge
from .publication import fixed_rate, prepare_directory, publish, rows
from .privacy import Redactor
from .vision import Pipeline, Vehicles

LOG = logging.getLogger("parking-edge")


class Processor:
    def __init__(self, capture, pipeline, stop, interval, preview=False):
        self.capture = capture
        self.pipeline = pipeline
        self.stop = stop
        self.interval = interval
        self.preview = preview
        self.result = None
        self.lock = threading.Lock()

    def run(self):
        last_frame = None

        def tick():
            nonlocal last_frame
            _, _, sample = self.capture.current()
            if sample is None or sample.number == last_frame:
                return
            last_frame = sample.number
            analysis = self.pipeline.analyze(sample.frame)
            with self.lock:
                self.result = (sample.generation, (sample.captured_at, analysis.status, analysis.occupancy,
                                                   uuid4().hex, analysis if self.preview else None))

        fixed_rate(self.stop, tick, self.interval)

    def current(self):
        connection, generation, _ = self.capture.current()
        with self.lock:
            if connection == "connected" and self.result is not None and self.result[0] == generation:
                return connection, generation, self.result[1]
        return connection, generation, None


def runtime():
    directory = Path(os.environ.get("PARKING_OUTPUT", "work/s5/public"))
    publish_seconds = seconds("PARKING_PUBLISH_SECONDS", 15, 0.5, 300)
    stale_seconds = seconds("PARKING_STALE_SECONDS", 30, publish_seconds, 1800)
    scheduler = os.environ.get("PARKING_SCHEDULER", "monotonic")
    if scheduler not in ("monotonic", "cron"):
        raise ValueError("Unknown publication scheduler")
    if scheduler == "cron" and (sys.platform != "linux" or publish_seconds != 15):
        raise ValueError("Cron publication uses a fixed 15-second interval in Linux")
    return directory, publish_seconds, stale_seconds, scheduler


def healthy(directory, interval):
    items = json.loads((directory / "occupancy.json").read_text(encoding="utf-8"))
    published = datetime.fromisoformat(items[0]["publishedAt"])
    return -2 <= (datetime.now(timezone.utc) - published).total_seconds() <= max(5, interval * 2)


def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    preview = os.environ.get("PARKING_LOCAL_VIEWER") == "1"
    web_token = os.environ.get("PARKING_WEB_PREVIEW_TOKEN")
    try:
        directory, interval, stale, scheduler = runtime()
        if sys.argv[1:] == ["--healthcheck"]:
            return 0 if healthy(directory, interval) else 1
        if sys.argv[1:]:
            LOG.error("Usage: python -m parking_edge [--healthcheck]")
            return 2
        calibration = Path(os.environ.get("PARKING_CONFIG", "edge/config/demo.json"))
        camera = load_camera(calibration)
        source, live = source_settings()
        replay = os.environ.get("PARKING_RTSP_REPLAY", "0")
        if replay not in ("0", "1") or (replay == "1" and not live):
            raise ValueError("Replay mode requires an RTSP source")
        source_mode = "rtsp_replay" if replay == "1" else ("rtsp" if live else "video")
        if web_token and not preview:
            raise ValueError("Web preview requires the private replay preview")
        if preview:
            if source_mode != "rtsp_replay" or not PREVIEW_PATH.parent.is_mount():
                raise ValueError("Preview requires a private replay mount")
            PREVIEW_PATH.unlink(missing_ok=True)
        model = Path(os.environ.get("PARKING_MODEL", "work/s5/assets/yolox-s.onnx"))
        privacy_assets = Path(os.environ.get("PARKING_PRIVACY_ASSETS", str(model.parent)))
        face_override = os.environ.get("PARKING_FACE_CASCADE")
        plate_override = os.environ.get("PARKING_PLATE_CASCADE")
        source_file = os.environ.get("PARKING_SOURCE_FILE")
        private_paths = [calibration, model, privacy_assets, PREVIEW_PATH.parent]
        private_paths += [Path(path) for path in (face_override, plate_override, source_file) if path]
        if not live:
            private_paths.append(Path(source))
        directory = prepare_directory(directory, private_paths)
        processing_interval = seconds("PARKING_PROCESS_SECONDS", 1, 0.1, 60)
        score = seconds("PARKING_VEHICLE_SCORE", 0.35, 0.01, 0.99)
    except Exception:
        if sys.argv[1:] != ["--healthcheck"]:
            LOG.error("Startup failed. Check source, calibration, model, timing and output configuration.")
        return 1
    try:
        redactor = Redactor(privacy_assets, face_override, plate_override, camera.privacy_masks)
    except Exception:
        mark_startup_failure(directory, camera, stale, source_mode, "privacy_error")
        return 1
    try:
        pipeline = Pipeline(camera, redactor, Vehicles(model, score))
    except Exception:
        mark_startup_failure(directory, camera, stale, source_mode, "inference_error")
        return 1
    stop = threading.Event()
    signal.signal(signal.SIGTERM, lambda *_: stop.set())
    signal.signal(signal.SIGINT, lambda *_: stop.set())
    capture = Capture(source, live, stop)
    processor = Processor(capture, pipeline, stop, processing_interval, preview)
    try:
        bridge = start_bridge(web_token, directory, interval, processor) if web_token else None
    except (ValueError, OSError):
        LOG.error("Could not start the local preview bridge")
        return 1
    threads = [
        threading.Thread(target=target, name=name, daemon=True)
        for name, target in (("capture", capture.run), ("processing", processor.run))
    ]
    for thread in threads:
        thread.start()
    previous = None

    def tick():
        nonlocal previous
        connection, generation, observation = processor.current()
        items = rows(camera, connection, observation, datetime.now(timezone.utc), stale, source_mode)
        try:
            publish(directory, items, camera)
        except OSError:
            LOG.error("Could not write public snapshot. Will retry on the next tick.")
            return
        status = (connection, items[0]["processingStatus"])
        if preview:
            try:
                write_preview(camera, items, observation[4] if observation else None, generation)
            except Exception:
                LOG.warning("Private preview unavailable for this publication")
        if previous != status:
            LOG.info("Snapshot status: %s / %s", *status)
            previous = status

    try:
        if scheduler == "cron":
            LOG.info("Publication scheduler: cron (15 seconds, UTC)")
            try:
                run_cron(stop, tick)
            except (OSError, RuntimeError):
                LOG.error("Cron publication worker could not run")
                return 1
        else:
            fixed_rate(stop, tick, interval)
    finally:
        stop.set()
        if bridge:
            bridge.shutdown()
            bridge.server_close()
        for thread in threads:
            thread.join(timeout=4)
    return 0


def mark_startup_failure(directory, camera, stale, source_mode, failure):
    LOG.error("Model startup failed: %s", failure)
    items = rows(camera, "connecting", None, datetime.now(timezone.utc), stale, source_mode, failure=failure)
    try:
        publish(directory, items, camera)
    except OSError:
        LOG.error("Could not publish the startup failure state")


if __name__ == "__main__":
    raise SystemExit(main())
