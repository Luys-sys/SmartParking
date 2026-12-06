import json
import math
import os
import re
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit

from .quiet_cv import cv2, np


@dataclass(frozen=True)
class Slot:
    id: int
    polygon: tuple
    width_m: float
    length_m: float
    kind: str
    location: tuple | None
    location_kind: str | None = None


@dataclass(frozen=True)
class Camera:
    id: str
    lot_id: int
    width: int
    height: int
    slots: tuple[Slot, ...]
    privacy_masks: tuple = ()


def _keys(value, required, optional=()):
    if not isinstance(value, dict) or not set(required) <= value.keys() <= set(required) | set(optional):
        raise ValueError("Invalid configuration fields")


def _integer(value, minimum, maximum):
    if type(value) is not int or not minimum <= value <= maximum:
        raise ValueError("Invalid integer")
    return value


def _number(value, minimum, maximum):
    if type(value) not in (int, float) or not minimum <= value <= maximum:
        raise ValueError("Invalid measurement")
    return value


def _point(value):
    if not isinstance(value, list) or len(value) != 2:
        raise ValueError("Invalid point")
    return value


def _polygon(vertices, width, height):
    if not isinstance(vertices, list) or not 3 <= len(vertices) <= 16:
        raise ValueError("Invalid vertex count")
    polygon = tuple(
        (_integer(x, 0, width - 1), _integer(y, 0, height - 1))
        for x, y in map(_point, vertices)
    )
    contour = np.asarray(polygon, dtype=np.int32)
    # Compare the ordered boundary to the hull. Reject interior, duplicate,
    # collinear and self-intersecting vertex orders before using OpenCV.
    hull = cv2.convexHull(contour).reshape(-1, 2).tolist()
    boundary = [list(point) for point in polygon]
    if len(hull) != len(boundary) or hull[0] not in boundary:
        raise ValueError("Polygon must be strictly convex")
    start = boundary.index(hull[0])
    rotated = boundary[start:] + boundary[:start]
    if rotated != hull and rotated != hull[:1] + hull[:0:-1]:
        raise ValueError("Polygon vertices must follow the boundary")
    return polygon


def load_camera(path):
    return parse_camera(json.loads(Path(path).read_text(encoding="utf-8")))


def parse_camera(data):
    _keys(data, ("cameraId", "lotId", "frameSize", "slots"), ("privacyMasks",))
    camera_id = data["cameraId"]
    if not isinstance(camera_id, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,48}", camera_id):
        raise ValueError("Invalid camera ID")
    size = data["frameSize"]
    _keys(size, ("width", "height"))
    width, height = (_integer(size[key], 16, 8192) for key in ("width", "height"))
    lot_id = _integer(data["lotId"], 1, 2147483647)
    slots = []
    ids = set()
    if not isinstance(data["slots"], list) or not 1 <= len(data["slots"]) <= 500:
        raise ValueError("Invalid slot count")
    for item in data["slots"]:
        _keys(item, ("slotId", "polygon", "vehicleSpace"), ("location",))
        slot_id = _integer(item["slotId"], 1, 2147483647)
        if slot_id in ids:
            raise ValueError("Duplicate slot ID")
        ids.add(slot_id)
        polygon = _polygon(item["polygon"], width, height)
        space = item["vehicleSpace"]
        _keys(space, ("widthM", "lengthM", "type"))
        if space["type"] not in ("standard", "disabled", "electric", "vip"):
            raise ValueError("Invalid vehicle space type")
        location = None
        location_kind = None
        if "location" in item:
            point = item["location"]
            _keys(point, ("longitude", "latitude"), ("kind",))
            location_kind = point.get("kind")
            if "kind" in point and location_kind not in ("illustrative", "surveyed"):
                raise ValueError("Invalid geographic coordinate kind")
            location = (_number(point["longitude"], -180, 180), _number(point["latitude"], -90, 90))
        slots.append(Slot(slot_id, polygon, _number(space["widthM"], 0.1, 30),
                          _number(space["lengthM"], 0.1, 40), space["type"], location, location_kind))
    masks = data.get("privacyMasks", [])
    if not isinstance(masks, list) or len(masks) > 64:
        raise ValueError("Invalid privacy mask count")
    return Camera(camera_id, lot_id, width, height, tuple(slots),
                  tuple(_polygon(mask, width, height) for mask in masks))


def source_settings():
    secret = os.environ.get("PARKING_SOURCE_FILE")
    value = Path(secret).read_text(encoding="utf-8").strip() if secret else os.environ.get("PARKING_SOURCE", "")
    if not value or any(ord(char) < 32 for char in value):
        raise ValueError("Camera source is required")
    if value.lower().startswith(("rtsp://", "rtsps://")):
        if urlsplit(value).hostname:
            return value, True
    elif Path(value).is_file():
        return str(Path(value).resolve()), False
    raise ValueError("Expected RTSP or a local file")


def seconds(name, default, minimum, maximum):
    value = float(os.environ.get(name, default))
    if not math.isfinite(value) or not minimum <= value <= maximum:
        raise ValueError("Invalid timing configuration")
    return value
