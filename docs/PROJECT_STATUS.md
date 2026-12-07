# S5 project status

## Integrated local Provider preview

The owner can now open the processed replay snapshot and occupancy map together at `http://localhost:5173/monitoring`. The opt-in preview uses the existing edge packet, accepts only a matching publication and blanks on unavailable input. The native viewer remains optional and the public map remains geometry-only. The user confirmed the earlier Windows deployment. The integrated release was verified with Linux Docker, SQL Server, PowerShell and Chromium. Native Windows verification remains open. [Windows update and launch](WINDOWS_DEMO.md) · [Verification](TEST_REPORT.md)

## Assignment completion follow-up

The user confirmed `4ede495` ran on Windows with continuous Garage RTSP and the previous native viewer. This follow-up correlates the private viewer with the real publication by frame ID and UTC timestamps, validates both public schemas, and adds `-Cron`, native calibration and specific-slot booking. Linux tests covered the continuous replay and the native calibration and viewer. The new launcher argument vectors were exercised under PowerShell 7. The updated Windows feature set still needs its first native run. [Current measurements](TEST_REPORT.md) · [University demonstration](DEMONSTRATION.md)

## Functional and classroom demonstration follow-up

The user verified the `1416f96` baseline on Windows, including monitoring, provider setup and driver booking. The follow-up adds signed-in reservation visualization with local-time filters, a public physical-only map, recorded TCP RTSP replay and a local vision viewer. Two additional clips have distinct verified calibrations. Windows upgrade instructions preserve the working database, configuration and downloads. [Current regression evidence](TEST_REPORT.md) · [Windows update and demonstration](WINDOWS_DEMO.md)

## Public preview follow-up from 80033ac

The existing port 5173 preview pointed at the legacy API on port 5015. That API allowed anonymous parking inventory reads. At `80033ac`, the React application showed S5 inside the signed-in Driver dashboard, and neither the landing page nor the Provider dashboard linked to it.

The site now opens on **Smart Parking Live Monitoring**. Both dashboards and the sign-in page link to the public monitor. The monitor displays the schematic, physical occupancy counts, the 15-second refresh interval, source and processing state, publication time, and privacy limits. The original Driver card and both authenticated workflows remain available. The preview can run from a revision-marked production build with a same-origin API proxy. [Browser and demonstration evidence](FINAL_REPORT.md) · [UI walkthrough](USER_GUIDE.md)

Chromium passed both role journeys against a fresh demo database, including Provider lot management and a confirmed Driver booking. Public monitoring refreshed after 15.01 seconds. Browser checks covered real occupied and invalid-frame unknown observations, an unavailable feed and recovery, and a 390-pixel viewport. [Detailed validation](FINAL_REPORT.md#preview-and-navigation-follow-up)

## Final completion pass from f3f9be5

| Workstream | Status |
| --- | --- |
| Backend and browser | JWT, role and ownership policies, validation, protected lot changes and concurrent reservation allocation implemented. SQL API and Chromium passed. |
| Face and plate | Selected aspect-preserving SCRFD with 80.67% recall on the 45-image holdout, up from 75.94% under the prior profile. Unchanged plate profile retained 99.44% recall on 180 original annotations. |
| Scheduling and outputs | Monotonic and literal cron Docker timings passed. Actual recorded holds demonstrate free and occupied, while a deliberate low-signal interval verifies unknown. JSON remains a root array. |
| Integration | Linux containers, SQL Server, application, expiry and loopback RTSP/reconnect passed. PowerShell 7 on Linux ran launcher Prepare and Api steps. |
| Delivery | Final reports, traceability, Windows walkthrough and guarded source-only archive workflow prepared. Project is ready for a recorded university demonstration on the validated Linux setup. |

Physical camera, Windows host, target-camera performance and production operations remain separate checks. The historical Git exposure requires action by any affected deployment owner. [Final evidence and limitations](FINAL_REPORT.md)

## Quality pass after e7602af

| Area | Completed and verified |
| --- | --- |
| Privacy detection | Investigated the three original plate examples and evaluated 180 annotated plates and 648 annotated faces. Deployed YOLOv9-t and SCRFD, with measured recall of 99.44% and 68.83% respectively on the original benchmark subsets. |
| Safe failure and visuals | Added independent redacted-buffer checks, opaque cores, fixed masks, unknown on heavy coverage or detector failure, and a guarded public output directory. 17 Python tests and a real missing-model startup passed. |
| Cadence and integration | Confirmed the 15-second worker meets the assignment's scheduler-equivalence clause. Final Docker cadence, RTSP, SQL/API and Chromium regressions passed. |
| Source, security and Windows | Removed the seed-record export from the source tip, cleared production npm audit findings, reviewed history and documentation, and added the complete PowerShell walkthrough. |

At that stage, physical-camera calibration, native Windows execution and backend authorization still required work. The final pass above records the updated state. See the [quality report](QUALITY_REPORT.md), [privacy evaluation](PRIVACY_EVALUATION.md) and [Windows guide](WINDOWS_DEMO.md).

## Initial MVP

The supplied SmartParking checkout at `db8bb36` is the baseline for `feature/s5-privacy-parking`. Development and test activity used local resources.

| Phase | Completed work and main files | Verification and remaining work |
| --- | --- | --- |
| 1. Repository audit | Inspected the original SQL export, models, API controllers, React routes and environment. Added `docs/REPOSITORY_AUDIT.md` and `database/bootstrap.sql`. | Baseline builds passed, baseline lint issues were reproduced, and SQL Server 2022 bootstrapped with the portable script after the historical export failed. The audit lists legacy issues. |
| 2. Architecture and planning | Added `AGENTS.md`, `docs/PROJECT_PLAN.md`, `docs/ARCHITECTURE.md` and `docs/REQUIREMENTS.md`. | Confirmed independent edge operation and read-only joining of observations to existing SQL lot and slot IDs. |
| 3. Computer vision | Added OpenCV capture, redaction and YOLOX inference under `edge/parking_edge/` and a pinned asset fetcher. | Local original and derived clips processed successfully. Network RTSP recovered in loopback. Physical camera verification remains. |
| 4. Semantic model | Added the v1 schema, sample calibration, privacy taxonomy, data dictionary and model attribution. | Schema, convex polygons, explicit geographic mapping and output allowlist verified. Field calibration and privacy model validation remain. |
| 5. Automation | Added fixed-rate publication, source recovery and expiry, plus JSON, GeoJSON and schematic files. | Measured 15-second updates and verified that paused publication propagates stale status to the API. |
| 6. Docker | Added an edge Dockerfile, Compose configuration, optional secret mount and environment example. | Docker worked with recorded and loopback RTSP sources. The recorded-video container became healthy. |
| 7. Application integration | Added the typed ASP.NET occupancy controller and React live occupancy card. Removed legacy client request-body logging and corrected initial-load lint issues. | SQL-backed endpoint and existing workflow checks passed. Chromium verified login, the responsive live view and polling. |
| 8. Testing | Added `edge/tests/` and repeatable verification scripts. Recorded actual results in `docs/TEST_REPORT.md`. | Passed 12 Python tests and the separate integration checks. Physical camera, target geography, deployment accuracy and production configuration remain unverified. |
| 9. Delivery | Updated README, installation and user instructions, API contract, documentation and defense guide. Added a repeatable recorded-video defense excerpt. | Verified that the excerpt generated free and occupied states at the 15-second publication interval. See [installation](INSTALLATION.md) for setup. |

Next deployment work is a calibrated pilot on an authorized camera, measurement against human ground truth and validation of site-specific privacy controls. The historical audit records the legacy findings. The final security review describes their current disposition.
