# University demonstration

Use the continuous Intel Garage recording with `Prepare -Replay -Cron -LocalViewer -Clip Garage`. It shows real vehicles moving among marked bays in low light. The default Traffic still-frame cycle remains useful for a repeatable fault example. [Windows workflow](WINDOWS_DEMO.md) · [Authorized footage and attribution](VIDEO_SOURCES.md)

## Walkthrough

1. Start the edge, API and frontend. Open **Smart Parking Live Monitoring** and point out **Recorded RTSP Replay**. FFmpeg publishes the recording to MediaMTX over TCP on the private Docker network. OpenCV receives and processes the stream. Neither endpoint publishes host video ports.
2. Sign in as the Provider. Create a lot only if your test database has no matching lot. Use **Manage spaces** to add a named space or rename an existing one. Copy its SQL ID from that dialog.
3. Run **Calibrate** for this lot if the stock calibration IDs do not match. Trace the polygons on the reduced-detail recorded view, use actual SQL IDs, and save the calibration. Optional geographic points are entered separately. For a classroom example, mark them **illustrative**. Reserve **surveyed** for coordinates obtained and approved for the actual site. Restart **Prepare** with the saved configuration and the same authorized recording.
4. Open **Viewer** locally and compare **Frame ID**, capture time, publication time and space states to **Feed status** and the public schematic. The private viewer renders the very sample used by the edge and uses gray blocks for the padded privacy regions, blue boxes for vehicles and color plus text for space states. Watch a car move into or out of a configured space. A missed face or plate can leave sensitive details, so keep the viewer local.
5. Inspect the JSON root array and GeoJSON FeatureCollection. Camera polygons are in image pixels. Points in GeoJSON are explicit longitude and latitude. Garage omits points by default. To demonstrate a populated geographic index, enter illustrative points with **Calibrate** and run with that configuration. The public files contain IDs, semantics and geometry.
6. Inspect the Supercronic logs and compare quarter-minute publication times. The cron worker triggers publication independently of capture and inference.
7. Sign in as a Driver. Choose a named **Parking space** in the reservation dialog, set a future time window, and confirm. **My Reservations** and the signed-in map display the exact space name. The selected window receives a reservation outline and physical colors continue to follow the recording. A simultaneous conflicting claim for the same space is rejected.
8. Run **PauseReplay** and wait for **Reconnecting** and **Unknown**. The native viewer shows a blank background with Unknown geometry. Run **ResumeReplay** and compare a new common frame ID after recovery. The stale-publication path can also be shown by stopping the edge while the API remains running.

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
