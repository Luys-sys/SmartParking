#!/usr/bin/env python3
"""Prepare recorded input for the 15-second demonstration."""
import argparse
from pathlib import Path
import shutil
import subprocess
import tempfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--demo-cycle", action="store_true",
                        help="add a labeled-in-the-guide low-signal interval to the recorded holds")
    args = parser.parse_args()
    assets = Path(__file__).resolve().parents[1] / "work/s5/assets"
    ffmpeg = shutil.which("ffmpeg")
    source = assets / "car-detection.mp4"
    target = assets / ("defense-demo-v3.mp4" if args.demo_cycle else "defense-demo-v2.mp4")
    if target.is_file():
        return
    if not ffmpeg or not source.is_file():
        raise SystemExit("Install FFmpeg and fetch the demo assets first.")
    # The original clip is 12.5 fps. Hold decoded frames at 12.00, 15.04 and 17.92 s.
    frames = (150, 188, 224)
    repeats = 249 if args.demo_cycle else 200
    graph = ["[0:v]split=3[s0][s1][s2]"]
    for index, frame in enumerate(frames):
        graph.append(f"[s{index}]trim=start_frame={frame}:end_frame={frame + 1},"
                     f"loop={repeats}:size=1:start=0,setsar=1,setpts=N/(12.5*TB)[v{index}]")
    command = [ffmpeg, "-nostdin", "-loglevel", "error", "-y", "-i", str(source)]
    streams = "[v0][v1][v2]"
    if args.demo_cycle:
        # This is deliberately invalid input. The service still classifies it itself.
        command += ["-f", "lavfi", "-i", "color=black:size=768x432:rate=5:duration=20"]
        streams += "[1:v]"
    graph.append(f"{streams}concat=n={len(frames) + int(args.demo_cycle)}:v=1:a=0[out]")
    with tempfile.NamedTemporaryFile(dir=assets, prefix=".defense-", suffix=".mp4", delete=False) as file:
        temporary = Path(file.name)
    try:
        subprocess.run(command + ["-filter_complex_threads", "1", "-filter_complex", ";".join(graph),
                                   "-map", "[out]", "-r", "5", "-c:v", "libx264", "-threads", "1",
                                   "-preset", "ultrafast", "-crf", "12", "-pix_fmt", "yuv420p", str(temporary)],
                       check=True)
        temporary.replace(target)
    finally:
        temporary.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
