# Smart Parking S5 final validation report

## Integrated local web preview

The Provider Live Monitoring page shows the same privacy-processed Garage frame used for the occupancy publication. A dedicated opt-in loopback listener checks the browser origin, Provider identity and ownership in SQL. The native viewer remains available. The tests exercised actual RTSP, Chromium rendering, image removal and the existing public contracts. The Windows update uses the existing Compose project and SQL database. Native Windows browser execution is still pending. [Test results](TEST_REPORT.md) · [Demonstration](DEMONSTRATION.md)

## Assignment completion follow-up

The continuous Garage RTSP replay was verified with literal Supercronic. A private native viewer used the actual edge publication and correlated it with the dashboard's frame ID. A native calibration run generated four database-backed regions, and inference from that calibration produced both semantic JSON and illustrative mapped GeoJSON points. The existing SQL schema supported adding, renaming and booking individual spaces with the same per-lot concurrency protection. [Measured test results](TEST_REPORT.md) · [University demonstration](DEMONSTRATION.md)

## Reservation map and recorded demonstrations

The user verified the previous project in Windows. The follow-up adds an authenticated map projection that uses the signed-in account and time window. It does not modify the physical occupancy API or SQL reservation allocation. Chromium verified identity-aware reservation markers and nine combinations of occupancy and booking status.

An internal Compose network carried the recorded RTSP stream from FFmpeg to MediaMTX and the edge. The checked API samples arrived at 15-second intervals and showed unknown during interruption, then fresh occupancy after recovery. Two additional sources, Intel Garage and MEVA Campus, were decoded with independently drawn polygons. The native viewer runs separately and displays only sampled redacted imagery. Its in-memory test covered real plate masks, a real face mask and a blank view on invalid input. Target camera performance and the new steps on a Windows host remain separate validations. [Current validation results](TEST_REPORT.md) · [Source and license details](VIDEO_SOURCES.md)

## Preview and navigation follow-up

The previous port 5173 listener targeted the legacy API at port 5015. An unsigned inventory request returned HTTP 200 there and HTTP 401 on the current API. The React source at `80033ac` embedded monitoring inside the authenticated Driver dashboard. The landing and Provider pages gave users no route to that feature.

The site now opens on `/monitoring`, which is also linked from both dashboards and sign-in. The view reports a geometry-only map, four physical counts, the source and its processing state, the last publication time and the limits of privacy detection. Driver bookings still use the reservation form and appear independently under **My Reservations**.

The preview test uses a separate SQL database, the current ASP.NET API and the real edge worker running the recorded demonstration video. To identify a production preview, build from `smartparking-web` with `VITE_API_BASE_URL=/api` and `VITE_BUILD_REVISION` set to the tested Git revision. Start `npm run preview` with `S5_API_PROXY_TARGET` set to the current API origin. The served HTML carries the revision in `meta[name="smartparking-revision"]`.

Chromium passed Provider signup, sign-in, lot creation, editing and deletion of a disposable lot. It passed Driver signup, vehicle creation, booking and confirmation under **My Reservations**. The public monitor issued its next anonymous request after 15.01 seconds and displayed a new timestamp. Browser captures confirmed a real occupied space and three unknown spaces during the deliberate invalid-frame interval. A simulated HTTP 503 removed occupancy counts and map geometry until the real endpoint recovered. The responsive check passed at 390 pixels. Anonymous inventory requests returned HTTP 401 through the restarted preview.

To exercise the public route and both account journeys, run `scripts/verify-browser.cjs` with the preview and API URLs and with Chromium and Playwright available. Use a fresh demo database with the demo video calibration for lot 1 and spaces 1–3. Setting `VERIFY_SCREENSHOTS_DIR` captures the actual browser views as the recorded feed cycles. [Feature locations and demo account setup](USER_GUIDE.md)

## Executive summary

The final feature branch is ready for a university demonstration using the licensed recorded input and the verified Linux/Docker setup. The assembled workflow covers provider setup, driver booking, all three physical states, the 15-second publication cadence, an anonymous index, and transport outage and recovery. The source preserves the existing ASP.NET, SQL Server, React and OpenCV architecture.

The original assignment asks for cron. The later implementation brief permits an equivalent, only in that later brief. The default remains monotonic, and a literal second-resolution Supercronic Docker option is available and tested. The expected JSON output already has a root array in both the edge file and HTTP endpoint.

## Completion matrix

| Area | Result |
| --- | --- |
| Edge capture and pre-inference privacy | Licensed recorded video and loopback RTSP passed. Face and plate detection, blur, opaque cores and fixed masks precede YOLOX. |
| Semantic grid and knowledge engineering | Configured pixel polygons, geographic points and physical space parameters verified. The privacy taxonomy references international principles and defines retention and access boundaries. |
| Outputs and automation | JSON array, GeoJSON FeatureCollection and geometry-only SVG verified. Both monotonic and literal cron Docker publication modes passed cadence checks. |
| Authorization and application | JWT configuration, role enforcement, account and resource ownership, lot resizing, and concurrent reservation checks passed on SQL Server. Chromium verified provider and driver flows and anonymous live availability. |
| Deployment and demonstration | Docker builds and health passed, including the actual three-state recorded cycle. Windows walkthrough and PowerShell launcher supplied. A Windows host and physical camera remain outside this environment. |
| Source and reporting | Requirements, proof, controls, licenses, defense and transfer instructions are in the source. The release workflow archives committed source without Git history, downloaded assets, dumps or private settings. |

[Individual assignment requirements](REQUIREMENTS.md), [knowledge engineering and privacy taxonomy](PRIVACY.md), [architecture and data flow](ARCHITECTURE.md)

## Implemented changes

- Added signed, expiring JWT sessions, credential request limits, validated input and authorization by default. Protected endpoints enforce account, provider and vehicle assignment ownership. Public occupancy remains an explicit anonymous exception.
- Serialized lot inventory updates and reservation allocation per lot. Safe resize and delete enforce child record history. Scheduled bookings and current physical occupancy remain independent.
- Selected a 960-pixel, aspect-preserving SCRFD profile with bounded multiview inference for larger inputs. Corrected mask overlap by measuring the actual union. YOLOv9-t plate inference retains its profile. Invalid output and insufficient evidence produce unknown.
- Added the optional pinned and checksum-verified cron target with a local publication trigger. Both modes reuse the resident decoder, privacy pipeline and output writer.
- Added the reproducible demonstration cycle, the Windows launcher and the guarded source-only archive tool.

## Privacy benchmark

The final model was chosen on development images. These comparisons use the same 45 disjoint holdout photographs with 507 original annotated faces for both deployment profiles. The earlier 68.83% result came from a different set.

| Condition | Precision before → after | Recall before → after | False negatives before → after |
| --- | ---: | ---: | ---: |
| Original faces | 83.33% → 84.16% | 75.94% → 80.67% | 122 → 98 |
| Darkened faces | 81.76% → 84.77% | 75.15% → 81.26% | 126 → 95 |
| Partly covered faces | 84.02% → 83.33% | 72.58% → 75.94% | 139 → 122 |
| Rotated +20° and shrunk | 79.41% → 80.11% | 53.25% → 57.99% | 237 → 213 |
| Half-scale faces | 82.20% → 86.52% | 54.64% → 63.31% | 230 → 186 |

Rerunning the unchanged plate model reproduced **89.95% precision and 99.44% recall** on 180 annotated plates, with one miss. The paired 24-frame runtime spot check produced the same 72 slot labels before and after. Its pipeline p50/p95 measured 3.36/5.91 seconds before and 2.90/3.85 seconds after on this workspace. The pace of live capture and publication remains separate from inference latency. See the [full counts and protocol](PRIVACY_EVALUATION.md).

## Final test evidence

| Check | Actual result |
| --- | --- |
| Python | 23 tests passed, including real licensed model inputs, masking union, fail-closed redaction, schema, stale data and cron trigger tests. |
| ASP.NET and SQL Server | Build passed with zero warnings. A fresh SQL Server 2022 schema bootstrapped. SQL-backed authorization tests passed for missing, malformed, forged and expired tokens, invalid issuer/audience, owner and role checks, rate limiting, oversized bodies, validation and per-lot concurrent allocation. |
| Browser | Chromium passed signup, login, role navigation, provider create/edit, driver vehicle and reservation forms, anonymous three-slot map, timestamp polling, reload, logout, HTTP 401 and expiry. It used the fresh SQL database and real edge output. ESLint and production build passed. The existing Vite chunk-size warning remains. |
| Monotonic Docker | Healthy final container published seven schema-valid snapshots. Gaps were 15.002, 14.998, 15.000, 15.003, 14.997 and 15.000 seconds. Free and occupied were inferred from recorded holds. The deliberately dark interval produced invalid-frame unknown. |
| Cron Docker | A clean cron output directory received five schema-valid snapshots. Gaps were 15.013, 15.039, 14.989 and 15.059 seconds. The crontab passed Supercronic's validator. |
| Source verification | Gitleaks reported zero current-tree matches. Targeted checks on the 115 source files found no active test credential values or large artifacts. Git history was reviewed separately. |
| Transport and stale data | Loopback RTSP passed connection, loss, unknown and recovery both on the host and in the final Docker image using a private source-file mount. Dummy credentials were absent from public files and edge logs. A separate end-to-end stop/start expired the real app's anonymous JSON and GeoJSON and restored a fresh publication after restart. |
| PowerShell | PowerShell 7 on Linux parsed the launcher and ran the Prepare and Api steps. Prepare started the edge, stdin schema initialization completed, and the API accepted a test provider registration. The managed SDK needed its existing NuGet cache. Windows-host execution remains unverified. |

The API initially returned 500 for Kestrel's oversized-request exception. The corrected handler preserves the 413 response with a generic problem body. The final authorization suite passed the same test.

## Security and remaining limits

The scoped checks cover login, token integrity, role/ownership enforcement, SQL allocation, source handling and the public allowlist. The current source excludes the legacy export. Old Git commits contain a historical JWT signing value and seeded records. Treat the historical value as compromised and let the deployment owner replace the old key and invalidate any old tokens. The public demo keeps identity and booking data behind authentication and exposes only the semantic index. [Security review](SECURITY_REVIEW.md)

Physical-camera RTSP, night and difficult views on the target camera, Windows-host execution and throughput on the final edge machine require those environments. Benchmark results describe the annotated test data. They do not certify anonymization or legal compliance. A real pilot also requires approved locations, camera permissions, deployment identity controls and a privacy assessment.

## Reproduce locally on Windows

Install Windows 11 x64, Docker Desktop with WSL 2 and Linux containers, PowerShell 7.4+, Python 3.12, .NET 8 SDK, Node.js 24 LTS and FFmpeg. Extract the checked source ZIP. From its project root run each line in a separate PowerShell terminal:

```powershell
pwsh -NoProfile -File .\scripts\start-windows-demo.ps1 -Step Prepare
pwsh -NoProfile -File .\scripts\start-windows-demo.ps1 -Step Api
pwsh -NoProfile -File .\scripts\start-windows-demo.ps1 -Step Web
```

Open `http://localhost:5173`. Register a provider and create one three-space lot in the fresh database. Register a driver, add a demo vehicle and reserve a future slot. Follow the recorded cycle, inspect the root array and GeoJSON, and perform the outage and recovery check. See the [complete Windows walkthrough](WINDOWS_DEMO.md), [demonstration](DEMONSTRATION.md) and [student defense guide](DEFENSE_GUIDE.md).

## Git and source delivery

The working branch is `feature/s5-privacy-parking`. Use `git log -3 --oneline` for the latest commits. The archive utility prints its exact commit and SHA-256. Use the [private source transfer and feature-branch review instructions](DELIVERY.md) for Windows and GitHub.
