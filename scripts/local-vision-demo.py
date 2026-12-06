#!/usr/bin/env python3
"""Read the edge's recorded demonstration preview through the local Docker CLI."""
import argparse
import json
import os
import queue
import re
import subprocess
import threading


def read_packet(project):
    try:
        container = subprocess.check_output(
            ["docker", "ps", "--filter", f"label=com.docker.compose.project={project}",
             "--filter", "label=com.docker.compose.service=edge", "--format", "{{.ID}}"],
            stderr=subprocess.DEVNULL, text=True, timeout=6,
        ).split()
        if len(container) != 1 or not re.fullmatch(r"[0-9a-f]{12,64}", container[0]):
            return None
        packet = json.loads(subprocess.check_output(
            ["docker", "exec", container[0], "python", "-m", "parking_edge.preview"],
            stderr=subprocess.DEVNULL, timeout=6,
        ))
        return packet
    except (OSError, subprocess.SubprocessError, ValueError):
        return None


def run(project):
    import tkinter as tk
    from tkinter import ttk

    try:
        endpoint = os.environ.get("DOCKER_HOST") or subprocess.check_output(
            ["docker", "context", "inspect", "--format", "{{.Endpoints.docker.Host}}"],
            stderr=subprocess.DEVNULL, text=True, timeout=6,
        ).strip()
    except (OSError, subprocess.SubprocessError):
        raise SystemExit("Start the local Docker Desktop engine before opening the viewer.") from None
    if not endpoint.startswith(("unix://", "npipe://")):
        raise SystemExit("The viewer requires a local Docker socket or named pipe.")
    root = tk.Tk()
    root.title("Smart Parking S5 · Synchronized local vision")
    status = tk.StringVar(value="Waiting for the edge publication…")
    details = tk.StringVar()
    ttk.Label(root, text="Recorded RTSP Replay · Local display only").pack(padx=14, pady=(12, 3))
    ttk.Label(root, text="Face and plate detection can miss details. Keep this view private.").pack(padx=14)
    screen = ttk.Label(root)
    screen.pack(padx=14, pady=8)
    ttk.Label(root, textvariable=status).pack(padx=14)
    ttk.Label(root, textvariable=details).pack(padx=14, pady=4)
    ttk.Label(root, text="Blue boxes: vehicles · Gray blocks: privacy masks · Polygons: physical states").pack(
        padx=14, pady=(2, 12))
    packets = queue.Queue(maxsize=1)
    closed = threading.Event()

    def poll():
        while not closed.is_set():
            packet = read_packet(project)
            try:
                packets.put_nowait(packet)
            except queue.Full:
                pass
            closed.wait(1)

    def update_display():
        try:
            packet = packets.get_nowait()
        except queue.Empty:
            root.after(100, update_display)
            return
        if packet is None:
            screen.configure(image="")
            screen.image = None
            status.set("Waiting for a current publication. Start Prepare -Replay -LocalViewer first.")
            details.set("")
        else:
            row = packet["rows"][0]
            screen.image = tk.PhotoImage(data=packet["png"], format="png")
            screen.configure(image=screen.image)
            frame_id = row.get("frameId", "No frame")
            status.set(f"{row['processingStatus']} · Frame {frame_id} · Captured {row['observedAt'] or '—'}")
            details.set(f"Published {row['publishedAt']} · Vehicles {packet['vehicles']} · "
                        f"Face masks {packet['faceMasks']} · Plate masks {packet['plateMasks']} · "
                        f"Fixed masks {packet['fixedMasks']}")
        root.after(100, update_display)

    threading.Thread(target=poll, daemon=True).start()
    root.after(100, update_display)
    try:
        root.mainloop()
    finally:
        closed.set()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", default="smartparking-s5-win")
    args = parser.parse_args()
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{1,39}", args.project):
        parser.error("Invalid Docker Compose project name")
    run(args.project)
