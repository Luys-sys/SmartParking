"""Pinned recordings authorized by their publishers for local demonstrations."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Recording:
    filename: str
    sha256: str
    url: str
    calibration: str


RECORDINGS = {
    "Traffic": Recording(
        "car-detection.mp4", "d31e0ebf194cc16e50eea784e7c3b0b1bb7976a4fb9b3fec26cb92a6704cca34",
        "https://raw.githubusercontent.com/intel-iot-devkit/sample-videos/57978890822836f2b4743852f04f62fc511757e4/car-detection.mp4",
        "demo.json",
    ),
    "Garage": Recording(
        "smart_parking_720p_30fps.mp4", "43500ea789c6947b06f52497ed90a86d93c7718cb2d2e512858ba098c0228c3d",
        "https://raw.githubusercontent.com/open-edge-platform/edge-ai-resources/4f002b31fae3af7361b1f43c48c243bd8d513d9b/videos/smart_parking_720p_30fps.mp4",
        "intel-garage.json",
    ),
    "Campus": Recording(
        "campus-security.mp4", "66bd666d420284e2650dfaa5cd2200efcef6083235059078dec84770035c775e",
        "https://raw.githubusercontent.com/supcon-international/plantbot/9c5405a79f8489b92295211a5525cb48d29c5028/integrations/demo/media/campus-security.mp4",
        "meva-campus.json",
    ),
}


if __name__ == "__main__":
    import argparse
    import json

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("clip", choices=RECORDINGS)
    recording = RECORDINGS[parser.parse_args().clip]
    print(json.dumps({"filename": recording.filename, "calibration": recording.calibration}))
