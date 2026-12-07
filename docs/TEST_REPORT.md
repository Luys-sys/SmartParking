# S5 test report

## Integrated Provider camera preview

| Check | Actual result |
| --- | --- |
| Browser image and map | Chromium decoded the Garage RTSP PNG and matched its SHA-256 to the local API response. Frame `51598f9a9987414c8ff34a10f50dad83` showed slots Free, Occupied, Free, matching the published timestamps and map. The frame contained one applied plate mask. Desktop, fullscreen and the 390-pixel layout passed. |
| Authorization | Anonymous and Driver views contained geometry and no camera image. The private listener returned 401 without a token, 403 for a Driver and 404 for a different Provider. It rejected requests through the ordinary API port, by IPv4 host alias, with an external or missing origin, and with a forwarded header. The edge rejected an unauthenticated bridge request. A mismatched publication ID returned 409. |
| RTSP and stale failure | Stopping FFmpeg hid the browser image and published Reconnecting with all spaces Unknown. Restarting the publisher showed a fresh processed image. Pausing only Supercronic while RTSP continued expired the image and returned 503. Resuming cron restored the preview. |
| Detector failure | Starting the real edge with a missing privacy model made the dashboard show Privacy processing failed and all spaces Unknown, removed the React image and returned 503 for the previous frame. Restoring the valid model returned a new preview. |
| Outputs and cadence | Five consecutive continuous Garage publications matched private frame IDs, capture timestamps and states. JSON and GeoJSON passed their edge and API schemas. A separate run verified three explicit illustrative GeoJSON points. Literal Supercronic gaps were 14.970, 15.044, 14.971 and 15.002 seconds. Space 2 changed from Free to Occupied and back to Free. |
| Regression | All 26 Python tests passed, including rejection of an already-published image on a current privacy failure or new connection generation. The SQL-backed API suite passed authorization, inventory changes, specific-slot concurrency, privacy allowlist and stale-observation tests. Chromium passed Provider edits, Driver booking, all nine physical/reservation combinations and the 15.02-second anonymous poll. .NET built without warnings or errors. ESLint and Vite build passed with the existing bundle-size warning. |

Tests ran on Linux with Docker, PowerShell 7, Chromium and SQL Server. The managed runner's NuGet restore failed to open its shared migration mutex, so the API launcher ran against the already-restored packages with `--no-restore` for this run. The integrated launch has yet to run on native Windows. Mask counts describe individual samples and do not measure detection accuracy. [Windows launch](WINDOWS_DEMO.md) · [Demonstration checks](DEMONSTRATION.md)

## Assignment completion follow-up

| Check | Actual result |
| --- | --- |
| Continuous Garage, stock calibration | Six private preview and SQL-backed public publications matched on frame ID, capture and publication timestamps, and slot states. Literal Supercronic gaps were 14.931, 14.988, 14.994, 15.000 and 15.036 s. Slot 1 changed from free at frame `f35bb05562c947bc9fd98c54322146c7` to occupied at `71511910994144659e39ef74a82e48b0` and later returned to free. Five masks were applied across these samples. |
| Interactive calibration and live result | Tk test selected the real Garage recording, authenticated to a Provider account, saved four convex mappings against actual SQL IDs and rejected a duplicate mapping. The configured RTSP service processed the saved result. Five synchronized publications passed the root array schema and nonempty GeoJSON schema through the edge and API. All four points were explicitly illustrative. Gaps were 15.064, 14.949, 15.006 and 14.988 s. Slot 4 changed from occupied at frame `1e5792cd7f2b44cfab08b53c95e5f0d7` to free at `ecc3254f583145c29c4a8eb16314071a`. |
| Actual native and browser views | On a private virtual display, Tk loaded a PNG with the same frame ID as the four public API records. Chromium displayed frame `bf944e6c593c422b8312213339d48a53` and all four physical states from the private packet, with only geometry in the page and no guest booking controls. |
| RTSP interruption | Stopping the real FFmpeg publisher produced all Unknown in the API and the private viewer. The preview had a blank background and no frame ID or vehicle or mask counts. Restarting the publisher restored a fresh frame ID. |
| SQL API and browser | Protected space changes preserved IDs, names and booking history. Disabled spaces were rejected and a space with a future booking could not be disabled. Three simultaneous claims for the same space produced one success. Chromium covered Provider and Driver journeys, selecting the named slot, the map and My Reservations, all nine overlay combinations, anonymous monitoring, mobile layout, authentication, and a 15.01 s poll. |
| Regression | .NET built with zero errors and warnings. ESLint and Vite build passed with the existing chunk-size warning. All 23 Python tests passed. The API suite validated fail-closed and stale snapshots. PowerShell 7 on Linux exercised both simulated Windows and Linux argument vectors and launched the continuous Cron replay with the native viewer enabled. |

The timing is from Linux Docker and reflects real Supercronic publications. Frame transitions are model outputs from continuous authorized footage. Mask counts are observations, with possible duplicates and misses. They say nothing about legal compliance or field accuracy. The user confirmed Windows execution of the previous release. The updated features remain unverified on a native Windows host. [Windows guide](WINDOWS_DEMO.md)

## Functional and demonstration follow-up

This run used Linux, Docker, SQL Server 2022, Python 3.12, .NET 8 and Chromium. The earlier Windows run was confirmed by the user. The new replay and viewer have not been rerun on a native Windows host.

| Check | Actual result |
| --- | --- |
| Build and lint | .NET solution built with zero warnings or errors. ESLint and Vite build passed. Vite retained its existing bundle-size warning. |
| SQL-backed API | Passed authorization, own/other map flags and exact half-open window boundaries. Guest access returned 401 and the map response contained only slot IDs and own-booking flags. Four concurrent overlapping requests for three spaces yielded three distinct assignments and one rejection. |
| Chromium | Passed Provider and Driver workflows, a real booking displayed as **Your reservation**, guest isolation, mobile layout, 401 and session expiry. Separate deterministic UI fixtures exercised all nine physical and booking combinations and confirmed polygon fills stayed unchanged. The public page repeated its request after 15.01 seconds. |
| Real Compose RTSP replay | Inferred an occupied space from received video. Three consecutive public publications were 15.000 seconds apart. Stopping only FFmpeg led to disconnected Unknown. Restart produced a fresh observation. Checked that the raw stream services publish no host ports and that the API exposes no source URL, image data or booking fields. |
| Edge regression | 23 Python tests passed, including pre-inference redaction, invalid input, occupied/free/unknown classification, schema and safe failure, capture recovery and both schedules. |
| Local viewer and calibrations | Real frame checks rendered six samples per clip in memory. Traffic showed 4 vehicle boxes and 2 plate masks. Garage showed 8 vehicle boxes, 3 plate masks and all three physical states. Campus showed 66 vehicle boxes, 1 face mask and 6 applications of its fixed mask. These are demo counts, with possible duplicates across frames, rather than accuracy estimates. An invalid input rendered Unknown geometry on a blank background. |
| Native window and launcher | A private virtual display verified Tk loaded a processed Garage image and showed an OK status. PowerShell 7 on Linux ran `Prepare -Replay` for Garage and Campus. Both calibrated streams published valid observations. Launcher `PauseReplay` and `ResumeReplay` stopped and restarted the Campus publisher. |

`scripts/verify-api.py` exercises a disposable database. `scripts/verify-browser.cjs` supports `VERIFY_SOURCE_LABEL='Recorded RTSP Replay'`. `scripts/verify-replay.py` stops and restarts the publisher for its test project. For the current viewer, `scripts/verify-synchronization.py` compares the private preview and public publications without opening a window. [Repeatable verification](DEMONSTRATION.md#repeatable-verification) · [Sample sources and attributions](VIDEO_SOURCES.md)

See the [final report](FINAL_REPORT.md) and [quality report](QUALITY_REPORT.md) for earlier test runs and [privacy evaluation](PRIVACY_EVALUATION.md) for the annotated benchmark.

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
