# S5 quality and validation report

This report describes the preceding quality pass. See the [final report](FINAL_REPORT.md) for the last validation pass.

The quality phase started at MVP commit `e7602af` on `feature/s5-privacy-parking`. Tests were run on a Linux x64 workspace with Docker, SQL Server 2022, Python 3.12, .NET 8, Node 24 and Chromium.

## Engineering changes

- Replaced the baseline face and plate cascades with SCRFD-500M and YOLOv9-t plate detection. The benchmark favored a single full-frame pass for plates and whole-frame, overlapping-window and conditional contrast passes for faces. [Model choices and measured results](PRIVACY_EVALUATION.md)
- Applied stronger padding and blur, opaque detection cores, and optional private fixed masks. Vehicle inference requires an independent redacted frame, and unsupported free readings are downgraded when the privacy masks obscure too much of the slot.
- Published a safe unknown snapshot for model startup failure after the public directory passes inspection. Rejected input paths and unexpected files within the publication directory. Credentials and raw images remain outside public files.
- Retained the allowed monotonic equivalent to cron. It publishes on fixed 15-second deadlines and skips overdue ticks. The capture and inference loops remain independent. [Original requirement interpretation](REQUIREMENTS.md)
- Removed the historical SQL export from the current tree, preserved the clean SQL bootstrap, replaced the frontend Axios dependency with browser Fetch, and upgraded React Router to 7.18.7.
- Added platform-neutral asset and demonstration-clip preparation commands and a complete Docker Desktop, SQL Server, ASP.NET and React walkthrough for Windows.

## Executed tests

| Check | Actual result |
| --- | --- |
| Annotated localization | 180 plate photographs with 180 annotated plates and 90 face photographs with 648 annotated faces, plus five derived stress variants. Raw counts, precision, recall, regional results and limitations are in the [evaluation](PRIVACY_EVALUATION.md). |
| Python suite | 17 tests passed, including actual model inference on recorded frames, blur and opaque masking, invalid and aliasing buffers, heavy-mask downgrade, real output formats, invalid calibration, and fixed-rate and skipped ticks. |
| Real missing-model startup | Exited with status 1. All three generated files contained the expected public structure, and the JSON reported unknown occupancy and `privacy_error` with no observation timestamp. The log contained neither the model path nor a traceback. |
| Final Docker recording | Non-root read-only container built and became healthy. Five successive publications had four 15.0-second gaps at millisecond reporting precision. The final selected models produced both free and occupied observations on the prepared clip. Schema, geographic points and geometry-only SVG checked. |
| RTSP regression | Host MediaMTX/FFmpeg playback passed connection, disconnect and reconnect. A first replay pass-through timed out. Retrying with a one-second test keyframe interval passed. The final Docker RTSP override also decoded the stream, loaded the mounted private source and reported unknown on disconnect. Dummy credentials were absent from checked logs and public files. |
| .NET and SQL API | Build passed without warnings. SQL-backed regression passed auth flows, lots/slots, vehicle assignments, reservation capacity and separation, typed public data, GeoJSON, and publication/observation expiry. |
| Live API failure and recovery | Stopping the final edge container let the SQL-backed API expire the snapshot to unknown. Restarting restored fresh observations. |
| Browser and frontend | ESLint passed. The production build passed and retained the 500 kB chunk warning. Chromium exercised driver and provider login, the live card, counts, map, polling, mobile width and provider lot creation. |
| npm security and install | Fresh lockfile install passed. Production audit went from four reported entries to zero after removing Axios and updating React Router. |
| Python and NuGet advisories | `pip-audit` found no advisory matches for 10 pinned packages applicable to the Linux run. The .NET list command did not complete in this environment. Comparing the 79 resolved packages directly against both NuGet advisory feed archives found no matches. These checks do not cover all native libraries or Docker OS packages. |
| Asset verification | Cross-platform installer downloaded and checked the pinned SHA-256 values. FFmpeg prepared the revised recorded defense clip successfully. |
| Tracked source | The staged source scan covered 99 files. Gitleaks reported zero findings, and targeted checks found no active credentials or model, photo, video or key artifacts. The largest file was the 114,359-byte lockfile. The separate Git history inspection identified an old JWT configuration value and the legacy seeded SQL export. |

A cadence check across a container replacement included one older snapshot and correctly failed its steady-state assertion. The recorded cadence above was measured after the final container was running. The service uses fresh timestamps and explicit state when restarted.

## Deployment checks still needed

A physical camera, Windows host, production authentication flow and target parking installation were unavailable. Before any real pilot, validate camera credentials and transport, native Windows setup if used, edge latency, privacy detection on the proposed camera's authorized footage, and site-specific governance. The browser and legacy API still have the authentication and reservation limitations in the [security review](SECURITY_REVIEW.md). The [Windows walkthrough](WINDOWS_DEMO.md) identifies the host assumptions and provides the command sequence.
