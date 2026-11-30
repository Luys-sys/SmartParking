import os
import signal
import sys
import threading
import unittest
from unittest.mock import MagicMock, Mock, patch

from parking_edge.__main__ import runtime
from parking_edge.cron import run_cron


class ScheduleConfigurationTests(unittest.TestCase):
    def test_monotonic_remains_default_and_supports_configurable_interval(self):
        with patch.dict(os.environ, {"PARKING_PUBLISH_SECONDS": "5"}, clear=True):
            _, interval, _, scheduler = runtime()
        self.assertEqual((interval, scheduler), (5, "monotonic"))

    @unittest.skipUnless(sys.platform == "linux", "cron target runs on Linux")
    def test_cron_requires_the_crontab_interval(self):
        with patch.dict(os.environ, {"PARKING_SCHEDULER": "cron"}, clear=True):
            _, interval, _, scheduler = runtime()
            self.assertEqual((interval, scheduler), (15, "cron"))
            os.environ["PARKING_PUBLISH_SECONDS"] = "5"
            with self.assertRaises(ValueError):
                runtime()

    def test_unknown_scheduler_is_rejected(self):
        with patch.dict(os.environ, {"PARKING_SCHEDULER": "invalid"}, clear=True):
            with self.assertRaises(ValueError):
                runtime()


@unittest.skipUnless(sys.platform == "linux", "cron target runs on Linux")
class CronWorkerTests(unittest.TestCase):
    def test_requests_are_coalesced_and_worker_receives_no_source_environment(self):
        original_handler = signal.getsignal(signal.SIGUSR1)
        stop = threading.Event()

        def send_triggers(_):
            signal.raise_signal(signal.SIGUSR1)
            signal.raise_signal(signal.SIGUSR1)

        worker = MagicMock()
        worker.__enter__.return_value = worker
        worker.poll.return_value = None
        with patch.dict(os.environ, {"PARKING_SOURCE": "credential-sentinel"}):
            with patch("parking_edge.cron.subprocess.Popen", return_value=worker) as spawn:
                with patch.object(stop, "wait", side_effect=send_triggers):
                    publish = Mock(side_effect=stop.set)
                    run_cron(stop, publish)

        publish.assert_called_once()
        worker.terminate.assert_called_once()
        worker.wait.assert_called_once_with(timeout=4)
        self.assertEqual(set(spawn.call_args.kwargs["env"]), {"PATH", "TZ", "PARKING_PUBLISH_PID"})
        self.assertEqual(signal.getsignal(signal.SIGUSR1), original_handler)

    def test_stopped_worker_fails_without_publishing(self):
        worker = MagicMock()
        worker.__enter__.return_value = worker
        worker.poll.return_value = 1
        publish = Mock()
        with patch("parking_edge.cron.subprocess.Popen", return_value=worker):
            with self.assertRaisesRegex(RuntimeError, "Cron worker exited"):
                run_cron(threading.Event(), publish)
        publish.assert_not_called()
        worker.terminate.assert_not_called()


if __name__ == "__main__":
    unittest.main()
