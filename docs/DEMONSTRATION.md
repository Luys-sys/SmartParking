# University demonstration

Use the continuous Intel Garage recording with `Prepare -Replay -Cron -WebPreview -Clip Garage`, then start **Api** and **Web** with `-WebPreview`. The recording shows real vehicles moving among marked bays in low light. [Windows workflow](WINDOWS_DEMO.md) · [Authorized footage and attribution](VIDEO_SOURCES.md)

## Walkthrough

1. Open **Smart Parking Live Monitoring** at `http://localhost:5173/monitoring`. Show that the unsigned page only displays the map and occupancy details. FFmpeg publishes the recording to MediaMTX over private TCP RTSP. OpenCV receives and processes the stream. The replay publishes no RTSP port to the host.
2. Sign in as the Provider. Create a lot only if your test database has no matching lot. Use **Manage spaces** to add a named space or rename an existing one. Copy its SQL ID from that dialog.
3. Run **Calibrate** for this lot if the stock calibration IDs do not match. Trace the polygons on the reduced-detail recorded view, use actual SQL IDs, and save the calibration. Optional geographic points are entered separately. For a classroom example, mark them **illustrative**. Reserve **surveyed** for coordinates obtained and approved for the actual site. Restart **Prepare** with the saved configuration and the same authorized recording.
4. Open **Live Monitoring** while signed in as the owner. In **Camera feed**, point out the matching observation, named spaces, gray privacy masks and blue vehicle boxes. Compare **Frame ID**, capture time and publication time under **Feed status** to the map and watch a vehicle move into or out of a space. Use **Fullscreen** to inspect the masked view. The camera updates at the same 15-second publication cadence as the map. Keep the demonstration local because redaction can miss sensitive details. The native **Viewer** step remains available.
5. Inspect the JSON root array and GeoJSON FeatureCollection. Camera polygons are in image pixels. Points in GeoJSON are explicit longitude and latitude. Garage omits points by default. To demonstrate a populated geographic index, enter illustrative points with **Calibrate** and run with that configuration. The public files contain IDs, semantics and geometry.
6. Inspect the Supercronic logs and compare quarter-minute publication times. The cron worker triggers publication independently of capture and inference.
7. Sign in as a Driver. Choose a named **Parking space** in the reservation dialog, set a future time window, and confirm. **My Reservations** and the signed-in map display the exact space name. The selected window receives a reservation outline and physical colors continue to follow the recording. A simultaneous conflicting claim for the same space is rejected.
8. Return to the owner session. Run **PauseReplay** and observe the camera blank, followed by **Reconnecting** and **Unknown** on the next publication. Run **ResumeReplay** and compare a new common frame ID after recovery. A stale publication can also be shown by stopping the edge while keeping the API running.

## Inspect in PowerShell

```powershell
(Invoke-RestMethod 'http://localhost:5015/api/occupancy') |
    Format-Table slotId,occupancy,frameId,observedAt,publishedAt
Invoke-RestMethod 'http://localhost:5015/api/occupancy/geojson' | ConvertTo-Json -Depth 8
docker exec smartparking-s5-win-edge-1 supercronic -test /app/parking_edge/publish.crontab
docker logs --tail 20 smartparking-s5-win-edge-1
```

If you set a custom API port or Compose project, use the corresponding URL and container name. Follow the recorded commands in the [Windows walkthrough](WINDOWS_DEMO.md).

## Repeatable verification

The scripts use the dependencies in `edge/requirements-test.txt`. With the demo and mapped SQL inventory running, run from the root:

```bash
python scripts/verify-edge.py work/s5/smartparking-s5-win-public --updates 5
python scripts/verify-synchronization.py work/s5/smartparking-s5-win-public --updates 6
```

Add `--expect-geographic-points` to the synchronization check when all demonstration spaces have assigned points. The verifier compares private and public metadata locally, validates both schemas and checks interval timing. It records observation identifiers and states without saving images. [Test report](TEST_REPORT.md)

For a separate end-to-end test on Linux, use a fresh demo SQL database and the stock three-space Garage calibration. Run `node scripts/verify-web-preview.cjs` with Playwright and Chromium installed. Set `VERIFY_PREVIEW_FAULTS_PROJECT` to the isolated Compose project to test publisher and cron interruption. Set `VERIFY_SCREENSHOTS_DIR` to a private directory under `work/s5` to capture the desktop, fullscreen, anonymous map and interruption views. The test creates synthetic accounts and a lot. Keep the screenshots local because they contain processed demonstration footage.
