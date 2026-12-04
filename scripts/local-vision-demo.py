#!/usr/bin/env python3
"""Inspect sampled, redacted frames from an authorized recording on the local display."""
import argparse
import hashlib
import queue
import sys
import threading
from pathlib import Path

from demo_recordings import RECORDINGS

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "edge"))

from parking_edge.config import load_camera
from parking_edge.privacy import Redactor
from parking_edge.quiet_cv import cv2, np
from parking_edge.vision import Pipeline, Vehicles

ASSETS = ROOT / "work/s5/assets"
COLORS = {"free": (112, 193, 20), "occupied": (65, 91, 239), "unknown": (178, 153, 128)}


def render(camera, analysis):
    frame = np.full((camera.height, camera.width, 3), (28, 24, 18), np.uint8)
    if analysis.status == "ok" and analysis.redacted is not None:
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
        state = analysis.occupancy[index][0] if analysis.occupancy is not None else "unknown"
        points = np.asarray(slot.polygon, dtype=np.int32)
        color = COLORS[state]
        cv2.polylines(frame, [points], True, color, 2)
        x, y = min(int(points[:, 0].min()), camera.width - 100), max(14, int(points[:, 1].min()) - 4)
        cv2.putText(frame, f"{slot.id} {state.title()}", (x, y), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 0, 0), 3)
        cv2.putText(frame, f"{slot.id} {state.title()}", (x, y), cv2.FONT_HERSHEY_SIMPLEX, 0.45, color, 1)
    return frame


def recording(clip):
    source = ASSETS / clip.filename
    with source.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != clip.sha256:
            raise ValueError("The Intel demo recording did not match its pinned checksum")
    camera = load_camera(ROOT / "edge/config" / clip.calibration)
    pipeline = Pipeline(camera, Redactor(ASSETS, masks=camera.privacy_masks), Vehicles(ASSETS / "yolox-s.onnx"))
    cap = cv2.VideoCapture(str(source), cv2.CAP_FFMPEG)
    if not cap.isOpened():
        cap.release()
        raise OSError("Could not decode the authorized demo recording")
    return camera, pipeline, cap


def run_viewer(camera, pipeline, cap):
    try:
        import tkinter as tk
        from tkinter import ttk
    except ImportError as error:
        cap.release()
        raise RuntimeError("The local viewer needs Python with Tcl/Tk installed") from error

    try:
        root = tk.Tk()
    except tk.TclError as error:
        cap.release()
        raise RuntimeError("Open the local viewer from a graphical desktop") from error
    root.title("Smart Parking S5 · Local vision demonstration")
    status = tk.StringVar(value="Loading the first processed sample…")
    ttk.Label(root, text="Authorized recording · Local classroom demonstration only").pack(padx=14, pady=(10, 2))
    ttk.Label(root, text="Face and plate detection can miss details. Keep this view on your own display.").pack(padx=14)
    screen = ttk.Label(root)
    screen.pack(padx=14, pady=8)
    ttk.Label(root, textvariable=status).pack(padx=14)
    ttk.Label(root, text="Blue boxes: vehicles   Gray blocks: privacy masks   Polygons: physical states").pack(padx=14, pady=(2, 10))
    available = queue.Queue(maxsize=1)
    closed = threading.Event()

    def process_recording():
        fps = cap.get(cv2.CAP_PROP_FPS)
        frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        stride = max(1, round(fps)) if 1 <= fps <= 240 else 25
        index = 0
        try:
            while not closed.is_set():
                cap.set(cv2.CAP_PROP_POS_FRAMES, index)
                ok, raw = cap.read()
                analysis = pipeline.analyze(raw if ok else None)
                frame = render(camera, analysis)
                if camera.width > 900:
                    frame = cv2.resize(frame, (900, round(camera.height * 900 / camera.width)),
                                       interpolation=cv2.INTER_AREA)
                rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                height, width = rgb.shape[:2]
                ppm = f"P6\n{width} {height}\n255\n".encode("ascii") + rgb.tobytes()
                try:
                    redaction = analysis.redacted
                    available.put_nowait((ppm, analysis.status, len(analysis.vehicles),
                                          redaction.face_masks if redaction else 0,
                                          redaction.plate_masks if redaction else 0))
                except queue.Full:
                    pass
                index = (index + stride) % max(1, frames)
                closed.wait(0.7)
        finally:
            cap.release()

    def update_preview():
        try:
            ppm, result, vehicles, faces, plates = available.get_nowait()
            screen.image = tk.PhotoImage(data=ppm, format="PPM")
            screen.configure(image=screen.image)
            status.set(f"Processing: {result.replace('_', ' ')} · Vehicles: {vehicles} · Face masks: {faces} · Plate masks: {plates}")
        except queue.Empty:
            pass
        if not closed.is_set():
            root.after(100, update_preview)

    thread = threading.Thread(target=process_recording, daemon=True)
    thread.start()
    root.after(100, update_preview)
    try:
        root.mainloop()
    finally:
        closed.set()
        thread.join(timeout=4)


def verify(camera, pipeline, cap):
    states = set()
    vehicles = faces = plates = fixed = 0
    fps = cap.get(cv2.CAP_PROP_FPS)
    for second in (0, 8, 12, 15, 18, 20):
        cap.set(cv2.CAP_PROP_POS_FRAMES, round(second * fps))
        decoded, raw = cap.read()
        if not decoded:
            raise RuntimeError("A verification sample could not be decoded")
        result = pipeline.analyze(raw)
        assert result.status == "ok" and result.redacted is not None
        assert not np.shares_memory(result.redacted.pixels, raw)
        assert render(camera, result).shape == raw.shape
        states.update(state for state, _ in result.occupancy)
        vehicles += len(result.vehicles)
        faces += result.redacted.face_masks
        plates += result.redacted.plate_masks
        fixed += len(camera.privacy_masks)
    failure = pipeline.analyze(np.zeros_like(raw))
    assert failure.status == "invalid_frame" and failure.redacted is None
    assert np.all(render(camera, failure)[-1, -1] == (28, 24, 18))
    assert vehicles > 0 and states
    print(f"Rendered six authorized samples in memory: {vehicles} vehicle boxes, {faces} face masks, "
          f"{plates} plate masks, {fixed} fixed masks, states {sorted(states)}")
    print("Invalid input rendered only the Unknown schematic with a blank background")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", action="store_true", help="Validate actual frames in memory without opening a window")
    parser.add_argument("--clip", choices=RECORDINGS, default="Traffic")
    options = parser.parse_args()
    try:
        camera, pipeline, cap = recording(RECORDINGS[options.clip])
    except (OSError, ValueError) as error:
        parser.exit(1, f"Cannot start the local demo: {error}. Run Prepare first.\n")
    if options.verify:
        try:
            verify(camera, pipeline, cap)
        finally:
            cap.release()
    else:
        try:
            run_viewer(camera, pipeline, cap)
        except RuntimeError as error:
            parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
