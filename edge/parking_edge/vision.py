from dataclasses import dataclass

from .privacy import RedactedFrame
from .quiet_cv import cv2, np


@dataclass(frozen=True)
class Vehicle:
    box: tuple[float, float, float, float]
    confidence: float


@dataclass(frozen=True)
class FrameAnalysis:
    status: str
    occupancy: list | None = None
    redacted: RedactedFrame | None = None
    vehicles: tuple[Vehicle, ...] = ()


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
        self.slot_bounds = []
        for polygon in self.polygons:
            contour = polygon.astype(np.int32)
            x, y, width, height = cv2.boundingRect(contour)
            self.slot_bounds.append((x, y, width, height, contour - np.array((x, y), dtype=np.int32)))

    def process(self, frame):
        analysis = self.analyze(frame)
        return analysis.status, analysis.occupancy

    def analyze(self, frame):
        if (not isinstance(frame, np.ndarray) or frame.dtype != np.uint8
                or frame.shape != (self.camera.height, self.camera.width, 3)):
            return FrameAnalysis("invalid_frame")
        # A near-uniform image cannot support a useful claim of an empty lot.
        preview = cv2.cvtColor(frame[::8, ::8], cv2.COLOR_BGR2GRAY)
        if preview.std() < 3:
            return FrameAnalysis("invalid_frame")
        try:
            private = self.redact(frame)
            if (not isinstance(private, RedactedFrame) or not isinstance(private.pixels, np.ndarray)
                    or private.pixels.dtype != frame.dtype or private.pixels.shape != frame.shape
                    or np.shares_memory(private.pixels, frame)):
                return FrameAnalysis("privacy_error")
            occluded = None
            if private.regions:
                occluded = np.zeros(frame.shape[:2], dtype=np.uint8)
                for region in private.regions:
                    cv2.fillConvexPoly(occluded, np.asarray(region, dtype=np.int32), 1)
        except Exception:
            # A failed privacy pass must never fall back to the original frame.
            return FrameAnalysis("privacy_error")
        try:
            vehicles = tuple(self.detect(private.pixels))
            results = []
            for index, (polygon, area) in enumerate(zip(self.polygons, self.areas)):
                state, confidence = classify(polygon, area, vehicles)
                if state == "free" and occluded is not None and self._mask_coverage(occluded, index) >= 0.35:
                    state = "unknown"
                results.append((state, confidence))
            return FrameAnalysis("ok", results, private, vehicles)
        except Exception:
            return FrameAnalysis("inference_error")

    def _mask_coverage(self, occluded, index):
        x, y, width, height, contour = self.slot_bounds[index]
        window = occluded[y:y + height, x:x + width]
        if not cv2.countNonZero(window):
            return 0.0
        # Only allocate the stencil for the current slot. Shared pixels count once.
        stencil = np.zeros(window.shape, dtype=np.uint8)
        cv2.fillConvexPoly(stencil, contour, 1)
        return cv2.mean(window, mask=stencil)[0]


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
