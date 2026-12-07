"""Compose-only, on-demand display of the actual published edge sample."""
import base64
import json
import os
from datetime import datetime, timezone
from pathlib import Path

from .publication import atomic_write

PATH = Path("/preview/current.json")
COLORS = {"free": (112, 193, 20), "occupied": (65, 91, 239), "unknown": (178, 153, 128)}


def render(camera, analysis, items):
    from .quiet_cv import cv2, np

    frame = np.full((camera.height, camera.width, 3), (28, 24, 18), np.uint8)
    if items[0]["processingStatus"] == "ok" and analysis and analysis.redacted is not None:
        private = analysis.redacted
        # Remove fine detail from the entire preview and cover the complete padded privacy regions.
        coarse = cv2.resize(private.pixels, (max(1, camera.width // 6), max(1, camera.height // 6)),
                            interpolation=cv2.INTER_AREA)
        frame = cv2.resize(coarse, (camera.width, camera.height), interpolation=cv2.INTER_NEAREST)
        for region in private.regions:
            cv2.fillConvexPoly(frame, np.asarray(region, dtype=np.int32), (90, 90, 90))
        for vehicle in analysis.vehicles:
            x, y, width, height = vehicle.box
            cv2.rectangle(frame, (round(x), round(y)), (round(x + width), round(y + height)), (240, 201, 87), 2)

    for index, slot in enumerate(camera.slots):
        state = items[index]["occupancy"]
        points = np.asarray(slot.polygon, dtype=np.int32)
        color = COLORS[state]
        cv2.polylines(frame, [points], True, color, 2)
        x, y = min(int(points[:, 0].min()), camera.width - 100), max(14, int(points[:, 1].min()) - 4)
        cv2.putText(frame, f"{slot.id} {state.title()}", (x, y), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 0, 0), 3)
        cv2.putText(frame, f"{slot.id} {state.title()}", (x, y), cv2.FONT_HERSHEY_SIMPLEX, 0.45, color, 1)
    return frame



def write_preview(camera, items, analysis, generation):
    from .quiet_cv import cv2

    image = render(camera, analysis, items)
    if camera.width > 900 or camera.height > 640:
        scale = min(900 / camera.width, 640 / camera.height)
        image = cv2.resize(image, (max(1, round(camera.width * scale)), max(1, round(camera.height * scale))),
                           interpolation=cv2.INTER_AREA)
    encoded, png = cv2.imencode(".png", image)
    if not encoded:
        raise ValueError("Could not render private preview")
    redaction = analysis.redacted if analysis and items[0]["processingStatus"] == "ok" else None
    atomic_write(PATH, json.dumps({
        "rows": items,
        "generation": generation,
        "png": base64.b64encode(png).decode("ascii"),
        "vehicles": len(analysis.vehicles) if redaction else 0,
        "faceMasks": redaction.face_masks if redaction else 0,
        "plateMasks": redaction.plate_masks if redaction else 0,
        "fixedMasks": len(camera.privacy_masks) if redaction else 0,
    }), permissions=0o600)


def read_preview(directory, interval):
    """Fail closed when publication and private rendering race or either is stale."""
    packet = json.loads(PATH.read_bytes())
    latest = json.loads((directory / "occupancy.json").read_bytes())
    if packet["rows"] != latest:
        return None
    now = datetime.now(timezone.utc)
    row = latest[0]
    age = (now - datetime.fromisoformat(row["publishedAt"])).total_seconds()
    if not -2 <= age < interval * 2:
        return None
    if row["processingStatus"] == "ok" and now >= datetime.fromisoformat(row["expiresAt"]):
        return None
    return packet


if __name__ == "__main__":
    packet = None
    if os.environ.get("PARKING_LOCAL_VIEWER") == "1":
        try:
            packet = read_preview(Path(os.environ["PARKING_OUTPUT"]), float(os.environ["PARKING_PUBLISH_SECONDS"]))
        except (OSError, ValueError, KeyError, IndexError, TypeError):
            pass
    print(json.dumps(packet))
