#!/usr/bin/env python3
"""Hold three frames from the recorded clip for the 15-second demo."""
from pathlib import Path
import shutil
import subprocess
import tempfile


def main():
    assets = Path(__file__).resolve().parents[1] / "work/s5/assets"
    ffmpeg = shutil.which("ffmpeg")
    source = assets / "car-detection.mp4"
    target = assets / "defense-demo-v2.mp4"
    if target.is_file():
        return
    if not ffmpeg or not source.is_file():
        raise SystemExit("Install FFmpeg and fetch the demo assets first.")
    # The original clip is 12.5 fps. Hold decoded frames at 12.00, 15.04 and 17.92 s.
    frames = (150, 188, 224)
    graph = ["[0:v]split=3[s0][s1][s2]"]
    for index, frame in enumerate(frames):
        graph.append(f"[s{index}]trim=start_frame={frame}:end_frame={frame + 1},"
                     f"loop=200:size=1:start=0,setpts=N/(12.5*TB)[v{index}]")
    graph.append("[v0][v1][v2]concat=n=3:v=1:a=0[out]")
    with tempfile.NamedTemporaryFile(dir=assets, prefix=".defense-", suffix=".mp4", delete=False) as file:
        temporary = Path(file.name)
    try:
        subprocess.run([ffmpeg, "-nostdin", "-loglevel", "error", "-y", "-i", str(source),
                        "-filter_complex", ";".join(graph), "-map", "[out]", "-r", "5", "-c:v", "libx264",
                        "-preset", "ultrafast", "-crf", "12", "-pix_fmt", "yuv420p", str(temporary)], check=True)
        temporary.replace(target)
    finally:
        temporary.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
