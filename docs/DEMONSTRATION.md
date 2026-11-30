# University demonstration

Use the prepared `defense-demo-v3.mp4` input. The preparation script holds three actual 768 × 432 frames from the checksum-pinned Intel traffic clip, then appends a deliberately dark, labeled-in-this-guide test interval. The last interval verifies failure behavior. The service derives all results from the input, including the unknown result. The sample polygons and geographic points are illustrative. [Models and video attribution](MODELS.md)

## Walkthrough

1. Start SQL Server, the edge, API and frontend. Show Docker health and open the public **Smart Parking Live Monitoring** landing page. [Windows workflow](WINDOWS_DEMO.md), [Docker workflow](DOCKER_DEPLOYMENT.md)
2. Choose **Sign in**, then **Register**. Create a Provider account and add a lot with three standard slots. Use an empty database so the slot IDs align with the default calibration. Select **Live Monitoring** in the Provider navigation to show the schematic polygons and counts.
3. Register and sign in as a separate Driver. Open **Live Monitoring** and show **Total**, **Free**, **Occupied** and **Unknown**, plus the recorded source, connection, processing state, last publication time and privacy limits. The Driver dashboard also shows a compact map.
4. The first recorded hold produces free spaces. The next two recorded holds drive occupied results in different regions. The deliberately dark interval causes `invalid_frame` and unknown. Let the clip wrap once if you start watching mid-cycle.
5. Show that timestamps progress about every 15 seconds and inspect the root JSON array and GeoJSON FeatureCollection. The SVG contains only geometry. An occupancy output contains current observations, so compare snapshots while the clip runs.
6. Add a demo vehicle and reserve a **future** slot. Show the confirmed time window and slot under **My Reservations**, then observe Live Monitoring continue to follow the video. The camera does not assign or cancel bookings.
7. Stop the edge and keep the API and frontend running. After up to 45 seconds from the last publication, the API renders unknown occupancy and connection with the original publication time. Start the same edge container and show a fresh snapshot. This tests loss of publication through the visible application.
8. Run the optional loopback test below to demonstrate an actual stream interruption and reconnect instead of waiting on a physical camera.

## Inspect the outputs in PowerShell

```powershell
(Invoke-RestMethod 'http://localhost:5015/api/occupancy') |
    Format-Table slotId,occupancy,publishedAt,connectionStatus,processingStatus
Invoke-RestMethod 'http://localhost:5015/api/occupancy/geojson' | ConvertTo-Json -Depth 8
Start-Process (Resolve-Path .\work\s5\smartparking-s5-win-public\parking-map.svg).Path
docker compose -p smartparking-s5-win stop edge
# Repeat the first command after the last snapshot has expired.
docker compose -p smartparking-s5-win start edge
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
