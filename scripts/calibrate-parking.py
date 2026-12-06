#!/usr/bin/env python3
"""Draw and save parking polygons for a lot owned by a signed-in provider."""
import argparse
import json
import sys
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "edge"))
from parking_edge.config import parse_camera
from parking_edge.publication import PUBLIC_FILES, atomic_write
from parking_edge.quiet_cv import cv2


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


class Inventory:
    def __init__(self, port):
        self.base = f"http://127.0.0.1:{port}/api"
        self.opener = build_opener(ProxyHandler({}), NoRedirect())
        self.token = None
        self.user_id = None

    def request(self, path, body=None):
        headers = {"Authorization": f"Bearer {self.token}"} if self.token else {}
        if body is not None:
            headers["Content-Type"] = "application/json"
        request = Request(self.base + path, json.dumps(body).encode() if body is not None else None, headers)
        with self.opener.open(request, timeout=8) as response:
            return json.load(response)

    def login(self, email, password):
        self.token = None
        data = self.request("/Auth/login", {"email": email, "password": password})
        if data["user"]["role"] != "provider":
            raise ValueError("Sign in with a Parking Provider account.")
        self.token = data["accessToken"]
        self.user_id = data["user"]["userId"]
        return self.lots()

    def lots(self):
        if not self.token:
            raise ValueError("Sign in as a provider first.")
        return self.request(f"/ParkingLots/provider/{self.user_id}")

    def slots(self, lot_id):
        if not any(lot["lotId"] == lot_id for lot in self.lots()):
            raise ValueError("Select a lot you own.")
        return self.request(f"/ParkingLots/{lot_id}/slots")


def configuration(camera_id, lot_id, width, height, slots, mappings):
    by_id = {slot["slotId"]: slot for slot in slots}
    selected = []
    for slot_id, region in mappings.items():
        if slot_id not in by_id:
            raise ValueError(f"Space ID {slot_id} is no longer part of your lot.")
        data = {**region, "slotId": slot_id}
        data["vehicleSpace"] = {**region["vehicleSpace"], "type": by_id[slot_id]["slotType"]}
        selected.append(data)
    payload = {"cameraId": camera_id, "lotId": lot_id, "frameSize": {"width": width, "height": height},
               "slots": selected}
    parse_camera(payload)
    return payload


class Calibrator:
    def __init__(self, root, port):
        self.root = root
        self.inventory = Inventory(port)
        self.lots = {}
        self.slots = {}
        self.mappings = {}
        self.points = []
        self.width = self.height = self.view_width = self.view_height = 0
        self.photo = None
        root.title("Smart Parking S5 · Local calibration")

        inputs = ttk.Frame(root, padding=8)
        inputs.pack(fill="x")
        self.email = self.entry(inputs, "Provider email", 0, 0, 22)
        self.password = self.entry(inputs, "Password", 0, 2, 16, show="*")
        ttk.Button(inputs, text="Sign in", command=self.login).grid(row=0, column=4, padx=6)
        ttk.Button(inputs, text="Select authorized recording", command=self.open_recording).grid(row=0, column=5, padx=6)
        ttk.Label(inputs, text="Your lot").grid(row=1, column=0)
        self.lot = ttk.Combobox(inputs, state="readonly", width=22)
        self.lot.grid(row=1, column=1)
        self.lot.bind("<<ComboboxSelected>>", self.choose_lot)
        ttk.Label(inputs, text="Space").grid(row=1, column=2)
        self.slot = ttk.Combobox(inputs, state="readonly", width=17)
        self.slot.grid(row=1, column=3)
        self.camera = self.entry(inputs, "Camera ID", 1, 4, 18)
        self.camera.insert(0, "local-replay")

        self.canvas = tk.Canvas(root, width=880, height=495, bg="#142139", highlightthickness=0)
        self.canvas.pack(padx=8)
        self.canvas.bind("<Button-1>", self.click)
        controls = ttk.Frame(root, padding=8)
        controls.pack(fill="x")
        self.space_width = self.entry(controls, "Width (m)", 0, 0, 5)
        self.space_width.insert(0, "2.5")
        self.space_length = self.entry(controls, "Length (m)", 0, 2, 5)
        self.space_length.insert(0, "5")
        self.longitude = self.entry(controls, "Longitude", 0, 4, 10)
        self.latitude = self.entry(controls, "Latitude", 0, 6, 10)
        self.location_kind = ttk.Combobox(controls, values=["illustrative", "surveyed"], state="readonly", width=12)
        self.location_kind.set("illustrative")
        self.location_kind.grid(row=0, column=8)
        for column, (label, handler) in enumerate((
            ("Undo vertex", self.undo), ("Clear vertices", self.clear), ("Save polygon", self.add),
            ("Remove polygon", self.remove), ("Save calibration…", self.save),
        )):
            ttk.Button(controls, text=label, command=handler).grid(row=1, column=column, columnspan=1, pady=6)
        self.status = tk.StringVar(value="Sign in, select a lot and recording, then click 3–16 polygon vertices in order.")
        ttk.Label(root, textvariable=self.status, wraplength=840).pack(padx=8, pady=(0, 10))

    @staticmethod
    def entry(parent, label, row, column, width, **options):
        ttk.Label(parent, text=label).grid(row=row, column=column, sticky="w", padx=4)
        entry = ttk.Entry(parent, width=width, **options)
        entry.grid(row=row, column=column + 1)
        return entry

    def login(self):
        try:
            lots = self.inventory.login(self.email.get(), self.password.get())
        except (OSError, ValueError):
            self.status.set("Provider sign-in failed. Check your credentials and the local API.")
            lots = []
        finally:
            self.password.delete(0, "end")
        self.lots = {f"{lot['lotName']} · {lot['lotId']}": lot["lotId"] for lot in lots}
        self.lot.configure(values=list(self.lots))
        self.lot.set("")
        self.choose_lot()

    def choose_lot(self, _event=None):
        self.mappings.clear()
        self.clear()
        self.slots = {}
        lot_id = self.lots.get(self.lot.get())
        if lot_id:
            try:
                self.slots = {f"{slot['slotNumber']} · {slot['slotId']}": slot
                              for slot in self.inventory.slots(lot_id)}
                self.status.set(f"{len(self.slots)} spaces loaded. Select one and trace its polygon.")
            except (OSError, ValueError):
                self.status.set("Could not load spaces for this lot. Sign in again.")
        self.slot.configure(values=list(self.slots))
        self.slot.set("")

    def open_recording(self):
        name = filedialog.askopenfilename(filetypes=[("Video", "*.mp4 *.avi *.mov *.mkv *.webm")])
        if not name or not Path(name).is_file():
            return
        if self.mappings and not messagebox.askyesno("Change recording", "Clear the current unsaved polygons?"):
            return
        cap = cv2.VideoCapture(name, cv2.CAP_FFMPEG)
        try:
            decoded, raw = cap.read()
        finally:
            cap.release()
        if not decoded or not all(16 <= dimension <= 8192 for dimension in raw.shape[:2]):
            self.status.set("Cannot decode this recording at a supported size.")
            return
        self.height, self.width = raw.shape[:2]
        scale = min(880 / self.width, 495 / self.height, 1.0)
        self.view_width, self.view_height = round(self.width * scale), round(self.height * scale)
        # Display deliberately reduced detail. The native sampled frame is never exported.
        coarse = cv2.resize(raw, (max(1, self.width // 6), max(1, self.height // 6)), interpolation=cv2.INTER_AREA)
        preview = cv2.resize(coarse, (self.view_width, self.view_height), interpolation=cv2.INTER_NEAREST)
        ppm = f"P6\n{self.view_width} {self.view_height}\n255\n".encode() + cv2.cvtColor(preview, cv2.COLOR_BGR2RGB).tobytes()
        self.photo = tk.PhotoImage(data=ppm, format="PPM")
        self.canvas.configure(width=self.view_width, height=self.view_height)
        self.mappings.clear()
        self.clear()
        self.status.set(f"Decoded {self.width} × {self.height} pixels. Only this reduced-detail view is displayed.")

    def click(self, event):
        if self.photo and len(self.points) < 16 and 0 <= event.x < self.view_width and 0 <= event.y < self.view_height:
            self.points.append([event.x * self.width // self.view_width, event.y * self.height // self.view_height])
            self.draw()

    def undo(self):
        if self.points:
            self.points.pop()
            self.draw()

    def clear(self):
        self.points = []
        self.draw()

    def draw(self):
        self.canvas.delete("all")
        if not self.photo:
            return
        self.canvas.create_image(0, 0, anchor="nw", image=self.photo)

        def screen(points):
            return [(x * self.view_width / self.width, y * self.view_height / self.height) for x, y in points]

        for slot_id, region in self.mappings.items():
            points = screen(region["polygon"])
            self.canvas.create_polygon(points, outline="#5eead4", fill="", width=2)
            self.canvas.create_text(*points[0], anchor="sw", text=str(slot_id), fill="#fff", font=("TkDefaultFont", 12, "bold"))
        points = screen(self.points)
        if len(points) >= 2:
            self.canvas.create_line(points, fill="#fbbf24", width=2)
        for x, y in points:
            self.canvas.create_oval(x - 3, y - 3, x + 3, y + 3, fill="#fbbf24")

    def add(self):
        slot = self.slots.get(self.slot.get())
        if not slot or not self.photo:
            self.status.set("Select a space from your lot and open a recording first.")
            return
        slot_id = slot["slotId"]
        if slot_id in self.mappings:
            self.status.set("This space is already mapped. Remove its polygon to redraw it.")
            return
        try:
            region = {"polygon": self.points, "vehicleSpace": {
                "widthM": float(self.space_width.get()), "lengthM": float(self.space_length.get()),
            }}
            if self.longitude.get() or self.latitude.get():
                region["location"] = {"longitude": float(self.longitude.get()),
                                      "latitude": float(self.latitude.get()), "kind": self.location_kind.get()}
            candidate = {**self.mappings, slot_id: region}
            configuration(self.camera.get(), self.lots[self.lot.get()], self.width, self.height,
                          self.slots.values(), candidate)
        except ValueError as error:
            self.status.set(f"Polygon rejected. {error}")
            return
        self.mappings = candidate
        self.clear()
        self.status.set(f"Saved polygon for {slot['slotNumber']} (ID {slot_id}). {len(candidate)} mapped.")

    def remove(self):
        slot = self.slots.get(self.slot.get())
        if slot and self.mappings.pop(slot["slotId"], None):
            self.draw()
            self.status.set(f"Removed polygon for {slot['slotNumber']}.")

    def save(self):
        try:
            lot_id = self.lots.get(self.lot.get())
            if not lot_id:
                raise ValueError("Select a lot you own.")
            slots = self.inventory.slots(lot_id)
            data = configuration(self.camera.get(), lot_id, self.width, self.height, slots, self.mappings)
            filename = filedialog.asksaveasfilename(defaultextension=".json", filetypes=[("Calibration", "*.json")])
            if filename:
                path = Path(filename)
                if path.name.casefold() in PUBLIC_FILES:
                    raise ValueError("Choose a calibration filename distinct from the reserved public snapshot files.")
                atomic_write(path, json.dumps(data, indent=2) + "\n", permissions=0o600)
                self.status.set(f"Saved {len(self.mappings)} validated polygons. Select this file with -Calibration.")
        except OSError:
            self.status.set("Could not verify lot ownership or save the file. Check API, session and path.")
        except ValueError as error:
            self.status.set(str(error))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--api-port", type=int, default=5015)
    options = parser.parse_args()
    if not 1 <= options.api_port <= 65535:
        parser.error("Invalid local API port")
    window = tk.Tk()
    Calibrator(window, options.api_port)
    window.mainloop()
