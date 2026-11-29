from dataclasses import dataclass
from pathlib import Path

from .quiet_cv import cv2, np


class Redactor:
    def __init__(self, face_path=None, plate_path=None):
        data = Path(cv2.data.haarcascades)
        self.cascades = [
            cv2.CascadeClassifier(str(face_path or data / "haarcascade_frontalface_default.xml")),
            cv2.CascadeClassifier(str(plate_path or data / "haarcascade_russian_plate_number.xml")),
        ]
        if any(cascade.empty() for cascade in self.cascades):
            raise ValueError("Privacy detectors could not be loaded")

    def __call__(self, frame):
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        gray = cv2.equalizeHist(gray)
        boxes = [
            box
            for cascade in self.cascades
            for box in cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=4)
        ]
        private = frame.copy()
        height, width = frame.shape[:2]
        for x, y, w, h in boxes:
            margin = round(max(w, h) * 0.18)
            region = private[max(0, y - margin): min(height, y + h + margin),
                             max(0, x - margin): min(width, x + w + margin)]
            if region.size:
                coarse = cv2.resize(region, (min(4, region.shape[1]), min(4, region.shape[0])),
                                    interpolation=cv2.INTER_AREA)
                blurred = cv2.GaussianBlur(coarse, (5, 5), 0)
                region[:] = cv2.resize(blurred, (region.shape[1], region.shape[0]),
                                       interpolation=cv2.INTER_LINEAR)
        return private


@dataclass(frozen=True)
class Vehicle:
    box: tuple[float, float, float, float]
    confidence: float


class Vehicles:
    """Decode the official YOLOX-S 640-pixel COCO export."""
    input_size = 640
    vehicle_classes = (2, 3, 5, 7)  # car, motorcycle, bus, truck

    def __init__(self, path, score_threshold=0.35):
        self.net = cv2.dnn.readNetFromONNX(str(path))
        self.score_threshold = score_threshold
        self.grids = []
        self.strides = []
        for stride in (8, 16, 32):
            indices = np.arange(self.input_size // stride)
            x, y = np.meshgrid(indices, indices)
            self.grids.append(np.stack((x, y), axis=-1).reshape(-1, 2))
            self.strides.append(np.full((x.size, 1), stride))
        self.grids = np.concatenate(self.grids)
        self.strides = np.concatenate(self.strides)

    def __call__(self, frame):
        height, width = frame.shape[:2]
        ratio = min(self.input_size / width, self.input_size / height)
        w, h = round(width * ratio), round(height * ratio)
        canvas = np.full((self.input_size, self.input_size, 3), 114, dtype=np.uint8)
        resized = cv2.resize(frame, (w, h), interpolation=cv2.INTER_LINEAR)
        canvas[:h, :w] = resized
        self.net.setInput(cv2.dnn.blobFromImage(canvas, swapRB=True))
        outputs = self.net.forward()
        if outputs.shape != (1, len(self.grids), 85) or not np.isfinite(outputs).all():
            raise ValueError("Unexpected vehicle model output")
        predictions = outputs[0]
        classes = predictions[:, 5:].argmax(axis=1)
        scores = predictions[:, 4] * predictions[:, 5:].max(axis=1)
        mask = np.isin(classes, self.vehicle_classes) & (scores >= self.score_threshold)
        selected = predictions[mask]
        sizes = np.exp(np.clip(selected[:, 2:4], -12, 12)) * self.strides[mask]
        centers = (selected[:, :2] + self.grids[mask]) * self.strides[mask]
        corners = (centers - sizes / 2) / ratio
        ends = (centers + sizes / 2) / ratio
        corners = np.clip(corners, (0, 0), (width, height))
        ends = np.clip(ends, (0, 0), (width, height))
        sizes = ends - corners
        valid = (sizes > 0).all(axis=1)
        boxes = np.concatenate((corners[valid], sizes[valid]), axis=1)
        scores = scores[mask][valid]
        classes = classes[mask][valid]
        keep = cv2.dnn.NMSBoxesBatched(boxes.tolist(), scores.tolist(), classes.tolist(),
                                       self.score_threshold, 0.5)
        return [Vehicle(tuple(boxes[i]), float(scores[i])) for i in keep]


class Pipeline:
    def __init__(self, camera, redact, detect):
        self.camera = camera
        self.redact = redact
        self.detect = detect
        self.polygons = [np.asarray(slot.polygon, dtype=np.float32) for slot in camera.slots]
        self.areas = [cv2.contourArea(polygon) for polygon in self.polygons]

    def process(self, frame):
        if (not isinstance(frame, np.ndarray) or frame.dtype != np.uint8
                or frame.shape != (self.camera.height, self.camera.width, 3)):
            return "invalid_frame", None
        # A near-uniform image cannot support a useful claim of an empty lot.
        preview = cv2.cvtColor(frame[::8, ::8], cv2.COLOR_BGR2GRAY)
        if preview.std() < 3:
            return "invalid_frame", None
        try:
            private = self.redact(frame)
        except (cv2.error, ValueError):
            return "privacy_error", None
        try:
            vehicles = self.detect(private)
            return "ok", [classify(poly, area, vehicles) for poly, area in zip(self.polygons, self.areas)]
        except (cv2.error, ValueError, OverflowError):
            return "inference_error", None


def classify(polygon, area, vehicles):
    best = 0.0
    confidence = None
    for vehicle in vehicles:
        x, y, w, h = vehicle.box
        box = np.asarray(((x, y), (x + w, y), (x + w, y + h), (x, y + h)), dtype=np.float32)
        overlap, _ = cv2.intersectConvexConvex(polygon, box)
        coverage = overlap / area
        best = max(coverage, best)
        if coverage >= 0.30:
            confidence = max(confidence or 0, vehicle.confidence)
    if confidence is not None:
        return "occupied", round(confidence, 4)
    if best >= 0.10:
        return "unknown", None
    return "free", None
