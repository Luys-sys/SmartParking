import json
import tempfile
import threading
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker

from parking_edge.__main__ import Processor, healthy
from parking_edge.capture import Capture, Sample
from parking_edge.config import load_camera
from parking_edge.publication import fixed_rate, geojson, publish, rows
from parking_edge.quiet_cv import np
from parking_edge.vision import Pipeline, Redactor, Vehicle

ROOT = Path(__file__).resolve().parents[1]
CAMERA = load_camera(ROOT / "config/demo.json")
NOW = datetime(2026, 11, 29, 12, tzinfo=timezone.utc)


def textured_frame():
    frame = np.zeros((CAMERA.height, CAMERA.width, 3), np.uint8)
    frame[::2] = 200
    frame[::8, ::16] = 30
    return frame


class PrivacyAndInferenceTests(unittest.TestCase):
    def test_redaction_precedes_detection_and_preserves_input(self):
        class Cascade:
            def __init__(self, box):
                self.box = box

            def detectMultiScale(self, gray, **_):
                self.gray = gray
                return [self.box]

        redactor = Redactor()
        face = Cascade((64, 64, 32, 32))
        plate = Cascade((160, 100, 40, 20))
        redactor.cascades = [face, plate]
        frame = textured_frame()
        original = frame.copy()

        def detect(private):
            self.assertFalse(np.shares_memory(frame, private))
            self.assertLess(private[64:96, 64:96].std(), frame[64:96, 64:96].std())
            self.assertLess(private[100:120, 160:200].std(), frame[100:120, 160:200].std())
            self.assertTrue(np.array_equal(frame[250:280], private[250:280]))
            return []

        self.assertEqual(Pipeline(CAMERA, redactor, detect).process(frame)[0], "ok")
        self.assertTrue(np.array_equal(frame, original))
        self.assertEqual(face.gray.shape, plate.gray.shape)

    def test_invalid_frames_and_privacy_error_do_not_reach_inference(self):
        def bad_redactor(_):
            raise ValueError("private details")
        def detect(_):
            self.fail("Invalid frame reached vehicle detector")
        pipeline = Pipeline(CAMERA, bad_redactor, detect)
        for invalid in (None, np.zeros((2, 2, 3)), np.zeros_like(textured_frame())):
            self.assertEqual(pipeline.process(invalid), ("invalid_frame", None))
        self.assertEqual(pipeline.process(textured_frame()), ("privacy_error", None))

    def test_inference_error_fails_closed(self):
        def detect(_):
            raise ValueError("invalid output")
        self.assertEqual(Pipeline(CAMERA, lambda frame: frame.copy(), detect).process(textured_frame()),
                         ("inference_error", None))

    def test_occupied_borderline_and_free(self):
        pipeline = Pipeline(CAMERA, lambda frame: frame.copy(), lambda _: [
            Vehicle((139, 12, 110, 65), 0.91),
            Vehicle((90, 352, 20, 73), 0.72),
        ])
        status, result = pipeline.process(textured_frame())
        self.assertEqual(status, "ok")
        self.assertEqual(result, [("occupied", 0.91), ("unknown", None), ("free", None)])


class SchemaTests(unittest.TestCase):
    def setUp(self):
        schema = json.loads((ROOT / "occupancy.schema.json").read_text())
        Draft202012Validator.check_schema(schema)
        self.validator = Draft202012Validator(schema, format_checker=FormatChecker())

    def test_semantic_contract_and_public_output_allowlist(self):
        observation = NOW, "ok", [("occupied", 0.87), ("unknown", None), ("free", None)]
        snapshot = rows(CAMERA, "connected", observation, NOW + timedelta(seconds=1), 30, "video")
        with tempfile.TemporaryDirectory() as temp:
            directory = Path(temp)
            publish(directory, snapshot, CAMERA)
            self.assertEqual({file.name for file in directory.iterdir()},
                             {"occupancy.json", "occupancy.geojson", "parking-map.svg"})
            items = json.loads((directory / "occupancy.json").read_text())
            self.validator.validate(items)
            self.assertEqual(items[0]["slotId"], 1)
            self.assertEqual(items[0]["pixelPolygon"][0], [140, 12])
            self.assertEqual(items[0]["vehicleSpace"]["widthM"], 2.5)
            features = json.loads((directory / "occupancy.geojson").read_text())["features"]
            self.assertEqual(features[0]["geometry"]["coordinates"], [-0.12782, 51.50741])
            svg = (directory / "parking-map.svg").read_text()
            self.assertIn("polygon", svg)
            self.assertNotIn("<image", svg)
            self.assertFalse(healthy(directory, 15))
            items[0]["rawFrame"] = "unexpected"
            self.assertFalse(self.validator.is_valid(items))
            del items[0]["rawFrame"]
            items[0]["publishedAt"] = "no timestamp"
            self.assertFalse(self.validator.is_valid(items))

    def test_stale_and_disconnected_fail_closed(self):
        observation = NOW, "ok", [("occupied", 0.7)] * 3
        cases = [
            ("connected", observation, NOW + timedelta(seconds=30), "stale", "stale"),
            ("reconnecting", None, NOW, "unavailable", "disconnected"),
            ("connecting", None, NOW, "unavailable", "waiting"),
        ]
        for connection, value, published, freshness, processing in cases:
            with self.subTest(connection=connection):
                items = json.loads(json.dumps(rows(CAMERA, connection, value, published, 30, "rtsp")))
                self.validator.validate(items)
                self.assertTrue(all(item["occupancy"] == "unknown" and item["confidence"] is None
                                    and item["freshness"] == freshness and item["processingStatus"] == processing
                                    for item in items))

    def test_geography_is_optional_and_never_derived_from_pixels(self):
        snapshot = rows(CAMERA, "connecting", None, NOW, 30, "rtsp")
        snapshot[0]["location"] = None
        self.assertEqual(len(geojson(snapshot)["features"]), 2)

    def test_calibration_rejects_bad_polygon_and_duplicate_ids(self):
        original = json.loads((ROOT / "config/demo.json").read_text())
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "config.json"
            original["slots"][0]["polygon"] = [[10, 10], [40, 40], [40, 10], [10, 40]]
            path.write_text(json.dumps(original))
            with self.assertRaisesRegex(ValueError, "boundary"):
                load_camera(path)
            original["slots"].pop(0)
            original["slots"][1]["slotId"] = original["slots"][0]["slotId"]
            path.write_text(json.dumps(original))
            with self.assertRaisesRegex(ValueError, "Duplicate"):
                load_camera(path)


class RuntimeTests(unittest.TestCase):
    def test_fixed_rate_15_seconds_without_worker_drift(self):
        class Clock:
            now = 0
            stopped = False

            def is_set(self):
                return self.stopped

            def wait(self, delay):
                self.now += delay
                return self.stopped
        clock = Clock()
        ticks = []

        def task():
            ticks.append(clock.now)
            clock.now += 2
            clock.stopped = len(ticks) == 4

        fixed_rate(clock, task, 15, lambda: clock.now)
        self.assertEqual(ticks, [0, 15, 30, 45])

    def test_generation_change_disallows_previous_result(self):
        stop = threading.Event()
        stream = Capture("unused", True, stop)
        processor = Processor(stream, None, stop, 1)
        processor.result = (0, (NOW, "ok", [("occupied", 0.7)] * 3))
        sample = Sample(3, 1, NOW, None)
        stream._set("connected", 1, sample)
        self.assertEqual(processor.current(), ("connected", None))
        stream._set("reconnecting", 2)
        self.assertEqual(processor.current(), ("reconnecting", None))

    def test_capture_retries_then_reconnects(self):
        frame = textured_frame()
        seen = []
        stop = threading.Event()

        class Stream:
            def isOpened(self):
                return True

            def read(self):
                if len(seen) == 1:
                    return False, None
                if len(seen) == 2:
                    seen.append("frame")
                    return True, frame
                stop.set()
                return False, None

            def release(self):
                pass

        def open_capture(*_):
            seen.append(capture.current()[0])
            return Stream()

        capture = Capture("rtsp://example.invalid/stream", True, stop, open_capture)
        capture.run()
        self.assertEqual(seen, ["connecting", "reconnecting", "frame"])
        self.assertEqual(capture.current()[0], "reconnecting")


if __name__ == "__main__":
    unittest.main()
