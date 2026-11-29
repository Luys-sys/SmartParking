#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."
destination="${1:-work/s5/assets}"
mkdir -p "$destination"

verify() {
    python3 - "$1" "$2" <<'PY'
import hashlib
import sys
with open(sys.argv[1], "rb") as asset:
    if hashlib.file_digest(asset, "sha256").hexdigest() != sys.argv[2]:
        raise SystemExit("Asset checksum mismatch")
PY
}

fetch() {
    local file="$destination/$1" checksum="$2" url="$3"
    if [[ -f "$file" ]] && verify "$file" "$checksum"; then
        return
    fi
    local temp
    temp="$(mktemp "$destination/.download.XXXXXXXX")"
    if curl --fail --location --silent --show-error --retry 2 --output "$temp" "$url" &&
       verify "$temp" "$checksum"; then
        mv "$temp" "$file"
    else
        rm -f "$temp"
        return 1
    fi
}

fetch yolox-s.onnx c5c2d13e59ae883e6af3b45daea64af4833a4951c92d116ec270d9ddbe998063 \
    https://github.com/Megvii-BaseDetection/YOLOX/releases/download/0.1.1rc0/yolox_s.onnx
fetch car-detection.mp4 d31e0ebf194cc16e50eea784e7c3b0b1bb7976a4fb9b3fec26cb92a6704cca34 \
    https://raw.githubusercontent.com/intel-iot-devkit/sample-videos/57978890822836f2b4743852f04f62fc511757e4/car-detection.mp4
