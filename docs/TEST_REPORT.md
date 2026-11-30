# S5 test report

The [final report](FINAL_REPORT.md) supersedes this historical run for the current feature branch.

See the [quality report](QUALITY_REPORT.md) for the current regression suite results and [privacy evaluation](PRIVACY_EVALUATION.md) for the annotated benchmark.

## MVP checks at e7602af

The test environment was Linux x86-64 with Python 3.12, OpenCV 4.12.0, .NET 8, Node 24, Chromium and Docker Engine 29. The database run used a disposable SQL Server 2022 Developer instance, version 16.0.4325.4.

| Check | Actual result |
| --- | --- |
| Baseline build and lint | .NET and Vite builds passed. The baseline React dashboards reported two ESLint effect errors and two dependency warnings. The build emitted a Vite chunk-size warning. |
| SQL Server setup | SQL Server accepted client connections. The original export failed on its Windows data path with errors 5133 and 1802. The portable bootstrap subsequently created the development schema and the API connected. |
| Unit and local inference, 12 tests | Passed. Coverage includes blur ordering and input preservation, redaction/inference failures, invalid and low-contrast frames, free/occupied/unknown, polygon validation, JSON Schema and timestamp format, GeoJSON mapping, fake-clock cadence, reconnect generation and stale states. |
| Actual YOLOX model | The unit integration test decoded the pinned Intel clip at 15 s and 18 s. The model marked slots 1 and 2 occupied in their respective frames and also reported free slots. The inputs went through the default redactor. |
| Actual privacy detectors | The face cascade made two detections on each of five sampled frames from the Intel head-pose clip and modified the corresponding image buffers. On three annotated ALPR examples the plate cascade covered the annotated plate in one image and missed the annotations in the other two. These spot checks provide no estimate of field recall. |
| Edge Docker Compose and health | Built and ran a non-root, read-only edge container. Docker reported it healthy. The managed build environment required passing its trusted CA to BuildKit, and the first start exposed unreadable copied files under the non-root user. The corrected build loaded the models and published all three files. |
| Default cadence and outputs | Four consecutive Compose publications had gaps of 15.002, 14.997 and 15.001 seconds. The snapshots validated against the schema, the SVG contained geometry and no embedded image, and the GeoJSON had the configured geographic points. The periodic samples of the original video reported free spaces. |
| Defense excerpt playback | Four independent host-process publications had gaps of 15.004, 14.996 and 15.001 seconds. Actual inference produced both free and occupied states across the publications. |
| RTSP transport and recovery | MediaMTX and FFmpeg loopback replay passed initial unavailability, connection, forced stream interruption and reconnect. A separate Docker Compose run also read RTSP using its mounted source file and published unknown on disconnection. Dummy credentials and the URL were absent from checked logs and public files. |
| SQL/API regression | Passed registration for both roles, duplicate rejection, correct and wrong-password login, lot creation with three slots, list/update, vehicle creation/list/duplicate rejection, three non-conflicting slot assignments for overlapping requests, rejection at capacity and reservation history. |
| SQL occupancy integration | Passed occupancy JSON, inventory filtering, GeoJSON MIME type and coordinate order, lot filtering, no-store headers, rejection of unsupported fields and stale snapshot handling. SQL still contained three available slot statuses and the three reservations after reading occupancy. |
| Live edge-to-API failure | Stopping the real edge container caused the SQL-backed API to invalidate the unchanged snapshot. The restarted container restored fresh observations. |
| Existing React interface | Final ESLint passed with zero errors and warnings. Vite built with the existing chunk-size warning. Headless Chromium verified driver and provider login, the live card, counts, three mapped polygons, timestamp polling, mobile-width layout and lot creation from the provider dashboard. |

The spot-check inputs were public sample files held locally. No raw input or model output images were added to the repository. [Intel face clip](https://github.com/intel-iot-devkit/sample-videos/blob/57978890822836f2b4743852f04f62fc511757e4/head-pose-face-detection-female-and-male.mp4), [annotated ALPR samples](https://github.com/sergiomsilva/alpr-unconstrained/tree/a5b333e710fe474e10ee385c4bb5582e058a3978/samples/train-detector).

## Reproduce

With the asset files fetched and a Python 3.12 environment active, run from the repository root.

```bash
python -m pip install -r edge/requirements-test.txt
PYTHONPATH=edge python -m unittest discover -s edge/tests -v
python scripts/verify-edge.py work/s5/public --updates 4
dotnet build
(cd smartparking-web && npm run lint && npm run build)
```

The cadence script expects a running edge process. To verify the API, run a separate local API instance with the development SQL database, port 5016, and `Occupancy__SnapshotPath` pointing to an empty test path. Reuse the connection configuration in the [installation guide](INSTALLATION.md). The regression test creates disposable records and removes its own snapshot.

```bash
export Occupancy__SnapshotPath="$PWD/work/s5/api-fixture/occupancy.json"
dotnet run --project SmartParking.API --no-launch-profile --urls http://localhost:5016
```

In a second terminal at the repository root:

```bash
python scripts/verify-api.py --snapshot work/s5/api-fixture/occupancy.json
```

For the loopback RTSP check, start a disposable local MediaMTX service and run the test with FFmpeg installed.

```bash
docker run --rm -d --name smartparking-rtsp-check -e MTX_RTSPTRANSPORTS=tcp \
  -p 127.0.0.1:18554:8554 bluenviron/mediamtx:1.15.6
python scripts/verify-rtsp.py
docker stop smartparking-rtsp-check
```

## Tests requiring deployment access

No physical camera, target lot or production credentials were supplied. Validate vendor-specific RTSP authentication and transport, the real camera's placement and calibration, varying lighting and weather, detector recall and latency on the target edge device. The loopback test validates real network decoding and recovery using recorded footage. The SQL checks cover the portable local schema and disposable records. They do not validate the historical export or a production database.

The scope did not include repairing legacy authorization, simultaneous reservation allocation or the existing lot-delete FK problem. See the [repository audit](REPOSITORY_AUDIT.md).
