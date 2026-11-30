"""Bridge a cron trigger to the existing in-process publication callback."""
import os
import signal
import subprocess
from pathlib import Path


def run_cron(stop, publish):
    requested = False

    def request(*_):
        nonlocal requested
        requested = True

    previous_handler = signal.signal(signal.SIGUSR1, request)
    try:
        with subprocess.Popen(
            ["supercronic", "-quiet", str(Path(__file__).with_name("publish.crontab"))],
            env={"PATH": "/usr/local/bin:/usr/bin:/bin", "TZ": "UTC", "PARKING_PUBLISH_PID": str(os.getpid())},
            stdin=subprocess.DEVNULL,
        ) as worker:
            try:
                while not stop.is_set():
                    if worker.poll() is not None:
                        raise RuntimeError("Cron worker exited")
                    if requested:
                        requested = False
                        publish()
                    stop.wait(0.1)
            finally:
                if worker.poll() is None:
                    worker.terminate()
                    try:
                        worker.wait(timeout=4)
                    except subprocess.TimeoutExpired:
                        worker.kill()
    finally:
        signal.signal(signal.SIGUSR1, previous_handler)
