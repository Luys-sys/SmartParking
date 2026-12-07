import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import Mock, patch

from parking_edge.preview_http import current_packet


class PreviewTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.directory = Path(folder.name)
        self.path = self.directory / "private.json"
        patcher = patch("parking_edge.preview.PATH", self.path)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.now = datetime.now(timezone.utc)
        self.row = {
            "lotId": 1, "slotId": 2, "occupancy": "free", "sourceMode": "rtsp_replay",
            "connectionStatus": "connected", "processingStatus": "ok", "freshness": "fresh",
            "frameId": "a" * 32, "observedAt": self.now.isoformat(), "publishedAt": self.now.isoformat(),
            "expiresAt": (self.now + timedelta(seconds=30)).isoformat(),
        }
        self.processor = Mock()
        self.processor.current.return_value = ("connected", 1, (self.now, "ok"))
        self.write_packet()

    def write_packet(self, generation=1):
        rows = [self.row]
        (self.directory / "occupancy.json").write_text(json.dumps(rows))
        self.path.write_text(json.dumps({
            "rows": rows, "generation": generation, "png": "test",
            "vehicles": 1, "faceMasks": 0, "plateMasks": 1, "fixedMasks": 0,
        }))

    def read(self):
        return current_packet(self.directory, 15, self.processor)

    def test_returns_only_the_allowed_fields(self):
        result = self.read()
        self.assertEqual(set(result), {"lotId", "frameId", "capturedAt", "publishedAt", "expiresAt", "spaces",
                                      "png", "vehicles", "faceMasks", "plateMasks", "fixedMasks"})
        self.assertEqual(result["spaces"], [{"slotId": 2, "occupancy": "free"}])

    def test_current_privacy_failure_and_disconnect_withhold_previous_png(self):
        self.processor.current.return_value = ("connected", 1, (self.now, "privacy_error"))
        self.assertIsNone(self.read())
        self.processor.current.return_value = ("reconnecting", 2, None)
        self.assertIsNone(self.read())
        self.processor.current.return_value = ("connected", 2, (self.now, "ok"))
        self.assertIsNone(self.read())
        self.write_packet(generation=2)
        self.assertIsNotNone(self.read())

    def test_expired_or_mismatched_publication_is_rejected(self):
        (self.directory / "occupancy.json").write_text(json.dumps([{**self.row, "occupancy": "occupied"}]))
        self.assertIsNone(self.read())
        self.row["expiresAt"] = (self.now - timedelta(seconds=1)).isoformat()
        self.write_packet()
        self.assertIsNone(self.read())
