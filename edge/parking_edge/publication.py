import json
import os
import tempfile
import time
from datetime import timedelta
from pathlib import Path

PUBLIC_FILES = ("occupancy.geojson", "parking-map.svg", "occupancy.json")


def prepare_directory(directory, private_paths):
    directory = directory.resolve()
    if any(path.resolve().is_relative_to(directory) for path in private_paths):
        raise ValueError("Private inputs must be outside the public directory")
    directory.mkdir(parents=True, exist_ok=True)
    for entry in directory.iterdir():
        if (entry.is_symlink() or not entry.is_file()
                or not (entry.name in PUBLIC_FILES or entry.name.startswith(".pending-"))):
            raise ValueError("The output directory must be dedicated to public snapshots")
    return directory


def rows(camera, connection, observation, now, stale_seconds, source_mode, failure=None):
    if observation is not None:
        observed_at, processing, result = observation[:3]
        expires = observed_at + timedelta(seconds=stale_seconds)
        freshness = "stale" if now >= expires else "fresh"
        if freshness == "stale":
            processing, result = "stale", None
    else:
        observed_at = expires = None
        freshness = "unavailable"
        processing = failure or ("disconnected" if connection == "reconnecting" else "waiting")
        result = None
    return [
        {
            "schemaVersion": 1,
            "cameraId": camera.id,
            "lotId": camera.lot_id,
            "slotId": slot.id,
            "pixelPolygon": slot.polygon,
            "frameSize": {"width": camera.width, "height": camera.height},
            "vehicleSpace": {"widthM": slot.width_m, "lengthM": slot.length_m, "type": slot.kind},
            "location": ({"longitude": slot.location[0], "latitude": slot.location[1],
                          **({"kind": slot.location_kind} if slot.location_kind else {})}
                         if slot.location else None),
            "occupancy": result[index][0] if result is not None else "unknown",
            "confidence": result[index][1] if result is not None else None,
            "observedAt": observed_at.isoformat() if observed_at else None,
            "publishedAt": now.isoformat(),
            "expiresAt": expires.isoformat() if expires else None,
            "freshness": freshness,
            "processingStatus": processing,
            "connectionStatus": connection,
            "sourceMode": source_mode,
            **({"frameId": observation[3]} if observation and len(observation) > 3 else {}),
        }
        for index, slot in enumerate(camera.slots)
    ]


def geojson(items):
    fields = ("cameraId", "lotId", "slotId", "occupancy", "connectionStatus", "processingStatus",
              "observedAt", "publishedAt", "expiresAt", "freshness", "sourceMode")
    return {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "geometry": {
                    "type": "Point",
                    "coordinates": [row["location"]["longitude"], row["location"]["latitude"]],
                },
                "properties": {**{key: row[key] for key in fields},
                               "coordinateKind": row["location"].get("kind", "unspecified"),
                               **({"frameId": row["frameId"]} if "frameId" in row else {})},
            }
            for row in items if row["location"] is not None
        ],
    }


def schematic(items, width, height):
    colors = {"free": "#20a394", "occupied": "#e27455", "unknown": "#64748b"}
    shapes = []
    for row in items:
        points = " ".join(f"{x},{y}" for x, y in row["pixelPolygon"])
        x = sum(point[0] for point in row["pixelPolygon"]) / len(row["pixelPolygon"])
        y = sum(point[1] for point in row["pixelPolygon"]) / len(row["pixelPolygon"])
        state = row["occupancy"]
        shapes.append(
            f'<polygon points="{points}" fill="{colors[state]}" stroke="#fff" stroke-width="2">'
            f'<title>Space {row["slotId"]}: {state}</title></polygon>'
            f'<text x="{x:.1f}" y="{y:.1f}" fill="#0b1829" text-anchor="middle" '
            f'dominant-baseline="central" font-size="16">{row["slotId"]}</text>'
        )
    # SVG contains only configured geometry and allowlisted states.
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img">'
        f'<title>Physical parking occupancy, {items[0]["sourceMode"]}, {items[0]["publishedAt"]}</title>'
        f'<rect width="{width}" height="{height}" fill="#edf2f7"/>' + "".join(shapes) + "</svg>"
    )


def atomic_write(path, content, permissions=0o644):
    temp = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                         prefix=".pending-", delete=False) as file:
            temp = Path(file.name)
            file.write(content)
        if os.name != "nt":
            temp.chmod(permissions)
        temp.replace(path)
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)


def publish(directory, items, camera):
    atomic_write(directory / "occupancy.geojson", json.dumps(geojson(items), allow_nan=False))
    atomic_write(directory / "parking-map.svg", schematic(items, camera.width, camera.height))
    atomic_write(directory / "occupancy.json", json.dumps(items, allow_nan=False))


def fixed_rate(stop, work, interval, clock=time.monotonic):
    deadline = clock()
    while not stop.is_set():
        work()
        deadline += interval
        now = clock()
        while deadline < now:
            deadline += interval
        if stop.wait(max(0, deadline - now)):
            break
