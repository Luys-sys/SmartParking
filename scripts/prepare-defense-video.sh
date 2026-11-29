#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."

destination=work/s5/assets/defense-demo.mp4
if [[ -e "$destination" ]]; then
    printf '%s\n' "The derived demonstration clip already exists."
    exit 0
fi
temporary="$(mktemp work/s5/assets/.defense-XXXXXXXX.mp4)"
trap 'rm -f "$temporary"' EXIT

# Hold three actual frames from the recorded clip for long enough to see
# each classification at the default 15-second publication interval.
filter='[0:v]split=3[x][y][z];'
filter+='[x]trim=start_frame=150:end_frame=151,loop=200:size=1:start=0,setpts=N/(12.5*TB)[a];'
filter+='[y]trim=start_frame=188:end_frame=189,loop=200:size=1:start=0,setpts=N/(12.5*TB)[b];'
filter+='[z]trim=start_frame=225:end_frame=226,loop=200:size=1:start=0,setpts=N/(12.5*TB)[c];'
filter+='[a][b][c]concat=n=3:v=1:a=0[out]'
ffmpeg -nostdin -loglevel error -y -i work/s5/assets/car-detection.mp4 \
    -filter_complex "$filter" -map '[out]' -r 5 -c:v libx264 -preset ultrafast -crf 12 -pix_fmt yuv420p \
    "$temporary"
mv "$temporary" "$destination"
