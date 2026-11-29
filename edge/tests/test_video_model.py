import os
import unittest
from pathlib import Path

from parking_edge.config import load_camera
from parking_edge.vision import Pipeline, Redactor, Vehicles, cv2

ROOT = Path(__file__).resolve().parents[2]
ASSETS = Path(os.environ.get("EDGE_TEST_ASSETS", ROOT / "work/s5/assets"))


@unittest.skipUnless((ASSETS / "yolox-s.onnx").is_file() and (ASSETS / "car-detection.mp4").is_file(),
                     "Run scripts/fetch-edge-assets.sh to test the actual YOLOX model")
class ModelIntegrationTest(unittest.TestCase):
    def test_vehicle_inference_on_recorded_frames(self):
        camera = load_camera(ROOT / "edge/config/demo.json")
        pipeline = Pipeline(camera, Redactor(), Vehicles(ASSETS / "yolox-s.onnx"))
        capture = cv2.VideoCapture(str(ASSETS / "car-detection.mp4"))
        self.addCleanup(capture.release)
        for milliseconds, expected_slot in ((15000, 0), (18000, 1)):
            with self.subTest(milliseconds=milliseconds):
                self.assertTrue(capture.set(cv2.CAP_PROP_POS_MSEC, milliseconds))
                ok, frame = capture.read()
                self.assertTrue(ok)
                status, result = pipeline.process(frame)
                self.assertEqual(status, "ok")
                self.assertEqual(result[expected_slot][0], "occupied")
                self.assertGreaterEqual(result[expected_slot][1], 0.35)
                self.assertIn(("free", None), result)
                self.assertEqual(len(result), len(camera.slots))


if __name__ == "__main__":
    unittest.main()
