#!/usr/bin/env python3
"""Fetch and verify the pinned local edge assets without installing model code."""
import argparse
import hashlib
from pathlib import Path
import shutil
import tempfile
from urllib.request import Request, urlopen


ASSETS = (
    ("yolox-s.onnx", "c5c2d13e59ae883e6af3b45daea64af4833a4951c92d116ec270d9ddbe998063",
     "https://github.com/Megvii-BaseDetection/YOLOX/releases/download/0.1.1rc0/yolox_s.onnx"),
    ("plate-yolov9t-384.onnx", "888397b96d761c89db40bc9c305838e8652660f5e282c2cadebbe8d2951a77a8",
     "https://github.com/ankandrew/open-image-models/releases/download/assets/yolo-v9-t-384-license-plates-end2end.onnx"),
    ("face-scrfd-500m.onnx", "5e4447f50245bbd7966bd6c0fa52938c61474a04ec7def48753668a9d8b4ea3a",
     "https://github.com/yakhyo/uniface/releases/download/weights/scrfd_500m_kps.onnx"),
    ("car-detection.mp4", "d31e0ebf194cc16e50eea784e7c3b0b1bb7976a4fb9b3fec26cb92a6704cca34",
     "https://raw.githubusercontent.com/intel-iot-devkit/sample-videos/57978890822836f2b4743852f04f62fc511757e4/car-detection.mp4"),
)


def checksum(path):
    with path.open("rb") as data:
        return hashlib.file_digest(data, "sha256").hexdigest()


def fetch(directory, name, digest, url):
    target = directory / name
    if target.is_file() and checksum(target) == digest:
        return
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=directory, prefix=".download-", delete=False) as output:
            temporary = Path(output.name)
            request = Request(url, headers={"User-Agent": "SmartParking-S5-asset-installer"})
            with urlopen(request, timeout=60) as response:
                shutil.copyfileobj(response, output)
        if checksum(temporary) != digest:
            raise ValueError(f"SHA-256 mismatch for {name}")
        temporary.replace(target)
    finally:
        if temporary:
            temporary.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    root = Path(__file__).resolve().parents[1]
    parser.add_argument("destination", nargs="?", type=Path, default=root / "work/s5/assets")
    args = parser.parse_args()
    args.destination.mkdir(parents=True, exist_ok=True)
    for name, digest, url in ASSETS:
        try:
            fetch(args.destination, name, digest, url)
        except (OSError, ValueError) as error:
            parser.exit(1, f"Could not verify or download {name}: {error}\n")
        print(f"Verified {name}")


if __name__ == "__main__":
    main()
