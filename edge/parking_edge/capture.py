import threading
import time
from dataclasses import dataclass
from datetime import datetime, timezone

from .quiet_cv import cv2


@dataclass(frozen=True)
class Sample:
    number: int
    generation: int
    captured_at: datetime
    frame: object


class Capture:
    def __init__(self, source, live, stop, open_capture=cv2.VideoCapture):
        self.source = source
        self.live = live
        self.stop = stop
        self.open_capture = open_capture
        self.lock = threading.Lock()
        self.state = "connecting", 0, None

    def current(self):
        with self.lock:
            return self.state

    def _set(self, connection, generation, sample=None):
        with self.lock:
            self.state = connection, generation, sample

    def run(self):
        generation = number = 0
        delay = 1
        while not self.stop.is_set():
            cap = None
            read_frame = False
            try:
                cap = self.open_capture(self.source, cv2.CAP_FFMPEG, [
                    cv2.CAP_PROP_OPEN_TIMEOUT_MSEC, 3500,
                    cv2.CAP_PROP_READ_TIMEOUT_MSEC, 3500,
                ])
                if cap.isOpened():
                    if not self.live:
                        fps = cap.get(cv2.CAP_PROP_FPS)
                        period = 1 / fps if 1 <= fps <= 240 else 1 / 25
                    while not self.stop.is_set():
                        started = time.monotonic()
                        ok, frame = cap.read()
                        if not ok:
                            break
                        read_frame = True
                        delay = 1
                        number += 1
                        self._set("connected", generation,
                                  Sample(number, generation, datetime.now(timezone.utc), frame))
                        if not self.live:
                            self.stop.wait(max(0, started + period - time.monotonic()))
            except Exception:
                read_frame = False
            finally:
                if cap is not None:
                    try:
                        cap.release()
                    except Exception:
                        read_frame = False
            if not self.live and read_frame:
                # Loop a finite demo clip at its source frame rate.
                continue
            generation += 1
            self._set("reconnecting", generation)
            self.stop.wait(delay)
            delay = min(delay * 2, 10)
