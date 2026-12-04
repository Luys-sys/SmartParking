# University demonstration

Use the prepared `defense-demo-v3.mp4` input. The preparation script holds three actual 768 × 432 frames from the checksum-pinned Intel traffic clip, then appends a deliberately dark, labeled-in-this-guide test interval. The last interval verifies failure behavior. The service derives all results from the input, including the unknown result. The sample polygons and geographic points are illustrative. [Models and video attribution](MODELS.md)

## Walkthrough

1. Start the edge with `Prepare -Replay`, then SQL Server, API and frontend. Show Docker health and open the public **Smart Parking Live Monitoring** landing page. Point out **Recorded RTSP Replay**. None of the replay containers publish video ports to the host. [Windows workflow](WINDOWS_DEMO.md), [Docker workflow](DOCKER_DEPLOYMENT.md)
2. Choose **Sign in**, then **Register**. Create a Provider account and add a lot with three standard slots. Use an empty database so the slot IDs align with the default calibration. Select **Live Monitoring** in the Provider navigation to show the schematic polygons and counts.
3. Register and sign in as a separate Driver. Open **Live Monitoring** and show **Total**, **Free**, **Occupied** and **Unknown**, plus the recorded source, connection, processing state, last publication time and privacy limits. The Driver dashboard also shows a compact map.
4. The first recorded hold produces free spaces. The next two recorded holds drive occupied results in different regions. The deliberately dark interval causes `invalid_frame` and unknown. Let the clip wrap once if you start watching mid-cycle.
5. Show that timestamps progress about every 15 seconds and inspect the root JSON array and GeoJSON FeatureCollection. The SVG contains only geometry. An occupancy output contains current observations, so compare snapshots while the clip runs.
6. Add a demo vehicle and reserve a **future** slot. Show the confirmed time window and slot under **My Reservations**. The compact map selects the booked window and outlines **Your reservation** in solid purple. Sign in as another account and select the same times to see a dashed **Reserved** outline. Public visitors see the physical map. The map's fill keeps following the video regardless of reservations.
7. Run the launcher with `-Step PauseReplay` to stop only FFmpeg. Keep MediaMTX, the edge, API and frontend running. Watch the dashboard show **Reconnecting** and **Unknown** with a new snapshot. Run `-Step ResumeReplay` and watch a fresh observation return. Stopping the edge itself can also be demonstrated, which produces a stale publication after the API deadline.
8. Switch to `Prepare -Replay -Clip Garage` or `Prepare -Replay -Clip Campus` to show different calibrations. In a private classroom session run `-Step Viewer -Clip Garage` or `-Step Viewer -Clip Campus` to show sampled processed frames, vehicle boxes, masks and physical space states. The viewer uses the selected recording in a native window. Keep it local because faces and plates may be missed. [Sources and attribution](VIDEO_SOURCES.md)

## Inspect the outputs in PowerShell

```powershell
(Invoke-RestMethod 'http://localhost:5015/api/occupancy') |
    Format-Table slotId,occupancy,publishedAt,connectionStatus,processingStatus
Invoke-RestMethod 'http://localhost:5015/api/occupancy/geojson' | ConvertTo-Json -Depth 8
Start-Process (Resolve-Path .\work\s5\smartparking-s5-win-public\parking-map.svg).Path
pwsh -NoProfile -File .\scripts\start-windows-demo.ps1 -Step PauseReplay
# Repeat the first command after the next publication.
pwsh -NoProfile -File .\scripts\start-windows-demo.ps1 -Step ResumeReplay
```

## Repeatable cadence and RTSP verification

The scripts use the test dependencies in `edge/requirements-test.txt`. Set up the Python virtual environment and run the commands from the source root. In Bash, adapt the output path to the selected Compose directory.

```bash
python3 scripts/prepare-defense-video.py --demo-cycle
python scripts/verify-edge.py work/s5/smartparking-s5-win-public --updates 7 --demo-cycle
docker run --rm -d --name s5-demo-rtsp -e MTX_RTSPTRANSPORTS=tcp \
  -p 127.0.0.1:18554:8554 bluenviron/mediamtx:1.15.6
python scripts/verify-rtsp.py
docker stop s5-demo-rtsp
```

The RTSP verifier sends the authorized downloaded clip to a disposable MediaMTX instance over loopback, observes the real edge decode, stops publishing, checks unknown status, and restarts the input. It logs pass/fail without exposing camera inputs or dummy credentials. The same Python commands work in PowerShell after activating the environment, with the Docker command on one line. The current result covers the replay, reconnection and application on Linux. [Final validation](FINAL_REPORT.md)
