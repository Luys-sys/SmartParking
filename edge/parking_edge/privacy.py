"""Find and redact sensitive regions. This module has no image output path."""
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import onnxruntime as ort

from .quiet_cv import cv2, np


@dataclass(frozen=True)
class Detection:
    box: tuple[float, float, float, float]  # left, top, right, bottom
    score: float


@dataclass(frozen=True)
class RedactedFrame:
    pixels: np.ndarray
    regions: tuple = ()
    face_masks: int = 0
    plate_masks: int = 0


def bounded(box, width, height):
    if not np.isfinite(box).all():
        raise ValueError("Invalid privacy coordinates")
    x0, y0, x1, y1 = box
    x0, x1 = max(0., x0), min(float(width), x1)
    y0, y1 = max(0., y0), min(float(height), y1)
    return (x0, y0, x1, y1) if x0 < x1 and y0 < y1 else None


class Cascade:
    def __init__(self, path):
        self.model = cv2.CascadeClassifier(str(path))
        if self.model.empty():
            raise ValueError("Privacy cascade could not be loaded")

    def __call__(self, frame):
        gray = cv2.equalizeHist(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY))
        boxes = self.model.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=4)
        return [Detection((x, y, x + w, y + h), 1.) for x, y, w, h in boxes]


def _session(path):
    options = ort.SessionOptions()
    options.intra_op_num_threads = 2
    options.inter_op_num_threads = 1
    options.log_severity_level = 4
    return ort.InferenceSession(str(path), sess_options=options, providers=["CPUExecutionProvider"])


class Faces:
    """SCRFD-500M input and distance-head decoding. Landmark outputs are unused."""
    size = 640
    strides = (8, 16, 32)

    def __init__(self, assets, threshold=0.4, size=640, aspect_canvas=False):
        self.model = _session(assets / "face-scrfd-500m.onnx")
        model_input, = self.model.get_inputs()
        if model_input.type != "tensor(float)" or model_input.shape[1] != 3:
            raise ValueError("Unexpected face model input")
        self.input_name = model_input.name
        self.output_names = [output.name for output in self.model.get_outputs()[:6]]
        if len(self.output_names) != 6:
            raise ValueError("Unexpected face model outputs")
        self.threshold = threshold
        self.size = size
        self.aspect_canvas = aspect_canvas

    def __call__(self, frame, size=None):
        size = self.size if size is None else size
        height, width = frame.shape[:2]
        ratio = size / max(width, height)
        w, h = max(1, round(width * ratio)), max(1, round(height * ratio))
        rows, columns = ((h + 31) // 32 * 32, (w + 31) // 32 * 32) if self.aspect_canvas else (size, size)
        canvas = np.zeros((rows, columns, 3), dtype=np.uint8)
        canvas[:h, :w] = cv2.resize(frame, (w, h))
        blob = cv2.dnn.blobFromImage(canvas, 1 / 128, mean=(127.5,) * 3, swapRB=True)
        outputs = self.model.run(self.output_names, {self.input_name: blob})
        detected = []
        for index, stride in enumerate(self.strides):
            centers = _anchor_centers(rows, columns, stride)
            scores = outputs[index].reshape(-1)
            distances = outputs[index + 3].reshape(-1, 4)
            if (len(scores) != len(centers) or len(distances) != len(centers)
                    or not np.isfinite(scores).all() or not np.isfinite(distances).all()):
                raise ValueError("Invalid face model result")
            selected = scores >= self.threshold
            center = centers[selected]
            distance = distances[selected] * stride
            corners = np.concatenate((center - distance[:, :2], center + distance[:, 2:]), axis=1)
            for box, score in zip(corners * (width / w, height / h, width / w, height / h), scores[selected]):
                bounded_box = bounded(box, width, height)
                if bounded_box is not None:
                    detected.append(Detection(bounded_box, float(score)))
        return suppress(detected)


@lru_cache(maxsize=24)
def _anchor_centers(rows, columns, stride):
    y, x = np.mgrid[:rows // stride, :columns // stride]
    centers = np.stack((x, y), axis=-1).reshape(-1, 2) * stride
    return np.repeat(centers, 2, axis=0)


class Plates:
    size = 384

    def __init__(self, assets, threshold=0.20):
        self.model = _session(assets / "plate-yolov9t-384.onnx")
        model_input, = self.model.get_inputs()
        if model_input.type != "tensor(float)" or list(model_input.shape[1:]) != [3, self.size, self.size]:
            raise ValueError("Unexpected plate model input")
        self.input_name = model_input.name
        self.threshold = threshold

    def __call__(self, frame):
        height, width = frame.shape[:2]
        ratio = self.size / max(width, height)
        w, h = max(1, round(width * ratio)), max(1, round(height * ratio))
        x, y = (self.size - w) // 2, (self.size - h) // 2
        canvas = np.full((self.size, self.size, 3), 114, np.uint8)
        canvas[y:y + h, x:x + w] = cv2.resize(frame, (w, h), interpolation=cv2.INTER_LINEAR)
        blob = cv2.dnn.blobFromImage(canvas, 1 / 255, swapRB=True)
        values, = self.model.run(None, {self.input_name: blob})
        if values.ndim != 2 or values.shape[1] != 7 or not np.isfinite(values).all():
            raise ValueError("Invalid plate model result")
        boxes = []
        for batch, left, top, right, bottom, label, score in values:
            if batch != 0 or label != 0 or not 0 <= score <= 1:
                raise ValueError("Unexpected plate model score or class")
            if score >= self.threshold:
                box = ((left - x) * width / w, (top - y) * height / h,
                       (right - x) * width / w, (bottom - y) * height / h)
                boxes.append(Detection(box, float(score)))
        return boxes


def tile_origins(width, height, tile_after=640):
    # Overlap keeps targets near window boundaries visible in more than one tile.
    if max(width, height) <= tile_after:
        return
    w, h = round(width * 0.65), round(height * 0.65)
    for y in (0, height - h):
        for x in (0, width - w):
            yield x, y, w, h


class MultiView:
    def __init__(self, detector, tile_after=640, tile_detector=None):
        self.detector = detector
        self.tile_after = tile_after
        self.tile_detector = detector if tile_detector is None else tile_detector
        self.clahe = cv2.createCLAHE(clipLimit=2.5, tileGridSize=(8, 8))

    def __call__(self, frame):
        height, width = frame.shape[:2]
        detections = []
        windows = [(0, 0, width, height), *tile_origins(width, height, self.tile_after)]
        for index, (x, y, w, h) in enumerate(windows):
            image = frame[y:y + h, x:x + w]
            detect = self.detector if index == 0 else self.tile_detector
            views = [image]
            luminance = cv2.cvtColor(image[::8, ::8], cv2.COLOR_BGR2GRAY)
            if luminance.mean() < 75 or luminance.std() < 24:
                lab = cv2.cvtColor(image, cv2.COLOR_BGR2LAB)
                lab[:, :, 0] = self.clahe.apply(lab[:, :, 0])
                views.append(cv2.cvtColor(lab, cv2.COLOR_LAB2BGR))
            for view in views:
                for hit in detect(view):
                    box = bounded(hit.box, w, h)
                    if box is not None:
                        x0, y0, x1, y1 = box
                        detections.append(Detection((x0 + x, y0 + y, x1 + x, y1 + y), hit.score))
        return detections


def suppress(detections):
    xywh = [(x0, y0, x1 - x0, y1 - y0) for x0, y0, x1, y1 in (hit.box for hit in detections)]
    indices = cv2.dnn.NMSBoxes(xywh, [hit.score for hit in detections], 0., 0.35)
    return [detections[index] for index in indices]


def face_views(assets):
    detector = Faces(assets, size=960, aspect_canvas=True)
    return MultiView(detector, tile_after=960, tile_detector=lambda tile: detector(tile, size=640))


class Redactor:
    def __init__(self, assets, face_path=None, plate_path=None, masks=()):
        assets = Path(assets)
        self.face = MultiView(Cascade(face_path)) if face_path else face_views(assets)
        self.plate = Cascade(plate_path) if plate_path else Plates(assets)
        self.masks = masks

    def __call__(self, frame):
        height, width = frame.shape[:2]
        # Keep every face view's coverage. Deduplication is only used for detection metrics.
        hits = [("face", hit) for hit in self.face(frame)] + [("plate", hit) for hit in self.plate(frame)]
        private = frame.copy()
        cores = []
        regions = list(self.masks)
        masks_applied = {"face": 0, "plate": 0}
        for kind, hit in hits:
            box = bounded(hit.box, width, height)
            if box is None:
                continue
            masks_applied[kind] += 1
            x0, y0, x1, y1 = box
            pad = max(3, round(max(x1 - x0, y1 - y0) * 0.25))
            x0, y0, x1, y1 = int(x0), int(y0), int(np.ceil(x1)), int(np.ceil(y1))
            cores.append((x0, y0, x1, y1))
            left, top = max(0, x0 - pad), max(0, y0 - pad)
            right, bottom = min(width, x1 + pad), min(height, y1 + pad)
            regions.append(((left, top), (right - 1, top),
                            (right - 1, bottom - 1), (left, bottom - 1)))
            region = private[top:bottom, left:right]
            # Reduce surrounding detail before removing all texture inside the detection.
            coarse = cv2.resize(region, (3, 3), interpolation=cv2.INTER_AREA)
            region[:] = cv2.resize(cv2.GaussianBlur(coarse, (5, 5), 0),
                                   (region.shape[1], region.shape[0]), interpolation=cv2.INTER_LINEAR)
        for x0, y0, x1, y1 in cores:
            private[y0:y1, x0:x1] = 114
        for polygon in self.masks:
            cv2.fillConvexPoly(private, np.asarray(polygon, dtype=np.int32), (114, 114, 114))
        return RedactedFrame(private, tuple(regions), masks_applied["face"], masks_applied["plate"])
