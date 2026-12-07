# Assignment requirements traceability

The original assignment excerpt asks for an automated cron worker. The later implementation brief allows a documented equivalent, and no independent instructor ruling was provided. The delivered project includes both schedules. Evidence below distinguishes validated Linux or loopback behavior from tests requiring a physical deployment. The numbered items follow the assignment sections.

| Requirement | Implementation and verification |
| --- | --- |
| 1 · Extend the existing ASP.NET 8, EF Core, SQL Server, React, Vite and Material UI project | Existing projects and route signatures remain the integration points. Final SQL and Chromium checks covered registration, JWT login, ownership, lots, vehicles and reservations. |
| 2 · Edge camera input | OpenCV FFmpeg capture supports RTSP and local video. Verified with real video and loopback RTSP in Python and Docker. Physical camera remains open. |
| 2 · Privacy transformations before occupancy | SCRFD and YOLOv9-t localize regions. Blurring, opaque cores and private configured masks operate in memory before a distinct redacted frame reaches YOLOX. Tested ordering and failure. |
| 2 · Free-space grid | Configured convex slot polygons map image observations to existing database IDs. Covered-area tests exercise occupied, free and unknown. |
| 2 · Public geospatial index every 15 seconds | Edge publishes GeoJSON on the same schedule as the observation snapshot. Explicit WGS84 points only. Recorded cadence and client expiry tested. |
| 2 · Anonymized JSON array | Schema v1 and serializer produce slot records without camera images, face boxes, plate boxes or OCR. Tested public output and strict API rejection. |
| 3 · Separate branch and working existing app | Local work continued from `f3f9be5` on the requested feature branch. SQL and Chromium regression results are recorded. |
| 3 · Reuse data and preserve reservation semantics | New API joins existing IDs and never modifies SQL slot or reservation state. Checked independent reservations and physical state. |
| 3 · Modular standalone Python and confidential configuration | Edge starts without ASP.NET/SQL. Configurable local path, private RTSP file and read-only dependency mounts. Repository and public output reviews executed. |
| 4 · Audit structure, controllers, entities, schema and endpoint inventory | [Repository audit](REPOSITORY_AUDIT.md) records baseline behavior, defects and reused components. |
| 4 · Retry SQL Server | SQL Server 2022 and the portable schema bootstrapped successfully. Original export failed on Windows paths and was removed from the source tip. |
| 4 · Investigate ESLint errors and warnings | Original effect diagnostics reproduced before remediation. Current lint passes; Vite retains its build-size warning. |
| 5 · Architecture and proposed layout | [Architecture and flow](ARCHITECTURE.md) describes capture, private buffers, inference, scheduler, snapshot, API and React. |
| 5 · Plan, traceability and security design | [Plan](PROJECT_PLAN.md), this matrix, [privacy taxonomy](PRIVACY.md) and [security review](SECURITY_REVIEW.md). |
| 6 · Live and recorded frame capture | File playback and real TCP RTSP replay exercised locally. The replay overlay uses FFmpeg and MediaMTX in a private Compose network. Replay is labeled separately from a physical camera. |
| 6 · Face localization | SCRFD-500M with aspect-preserving 960-pixel input, bounded tiles and conditional contrast. A 45-image disjoint holdout showed 75.94% → 80.67% recall. Target-camera recall remains open. |
| 6 · Plate localization | YOLOv9-t full-frame pass selected after comparison with multiview. Evaluated annotated US, EU and Brazil data and original misses. Field recall remains open. |
| 6 · Blur and redact frame buffer | Padded coarse blur and opaque region cores. Independent pixel buffer assertion, fixed-mask coverage and inference-spy tests. |
| 6 · Occupancy model | YOLOX-S vehicle detections feed polygon overlap. Real recorded frames and scripted detections tested. |
| 6 · Configurable source and polygons | Environment or private file, dedicated calibration JSON and optional private masks. Polygon and directory validation tested. |
| 6 · Free, occupied, unknown and confidence | Three states checked. Confidence is a detector score only for qualifying occupied states. The union of applied privacy masks downgrades unsupported free claims to unknown. Verified all three states through the prepared video cycle. |
| 6 · Invalid frames, retry and safe errors | Invalid frame gate, reconnect generation, bounded backoff and failed model startup snapshots. No private error text or frame fallback is published. |
| 6 · Privacy-preserving preview | Geometry-only SVG and React map. Integration checks verify no embedded image. |
| Synchronized visual evidence | The edge generates the preview image and public states from one result. The Provider web preview compares frame ID, timestamps and states to the schematic. The native viewer remains available. [Verification](TEST_REPORT.md) |
| Operator calibration | Native tool authenticates to the loopback API as the owning provider, reads actual slots, takes image dimensions from the recording and validates each polygon with the edge parser. Verified a four-slot calibration and actual RTSP inference. |
| 6 · Model license, choice and limitations | [Models and licenses](MODELS.md) and [benchmark](PRIVACY_EVALUATION.md). |
| 7 · Camera, lot and slot identifiers | Opaque camera ID and existing integer inventory IDs in a typed contract. SQL integration tests include unmatched rows. |
| 7 · Slot polygons and vehicle-space attributes | Pixel coordinates, frame dimensions and space width, length and type. Geometry and schema validated. |
| 7 · Physical state, observation time and confidence | Timestamp applied to the captured sample. Failure before frame receipt yields no observation timestamp. |
| 7 · Freshness and processing/connection status | Snapshot and observation expiry, stale downgrades, startup failure and reconnect states tested. |
| 7 · JSON schema, mapping and dictionary | [Schema](../edge/occupancy.schema.json) and [semantic dictionary](SEMANTIC_MODEL.md). |
| 7 · Pixel and geographic mapping | Independent pixel polygons and explicit longitude-first points. Geographic provenance is illustrative, surveyed or unspecified. Both actual public outputs validated against strict JSON and GeoJSON schemas. |
| 7 · Retention and international privacy principles | [Privacy taxonomy](PRIVACY.md) includes retention, access boundaries and sourced GDPR, EDPB, OECD and NIST references. Field compliance assessment remains open. |
| 8 · Literal cron | Pinned Supercronic runs every 15 seconds with the Windows launcher's `-Cron` option. Verified the real scheduler and measured publication intervals on continuous RTSP. [Cron configuration](CRON.md). |
| 8 · Automated generation, timestamps and interval | Default 15-second monotonic scheduler and literal UTC-quarter-minute cron. Capture, processing and publishing remain independent. Docker timing, missed ticks and recovery tested. |
| 8 · Public index and safe logs | JSON, GeoJSON and schematic output; fixed status messages. RTSP secret sentinel checked against outputs and logs. |
| 9 · Docker, dependencies and compose | Pinned base and dependencies, Compose, optional RTSP secret-file mount and environment example. Linux Docker built and executed. |
| 9 · Health and independent execution | Liveness checks current snapshot publication. Source health is exposed separately. Native Python and Docker both exercised. |
| 9 · Reproducible installation | [Installation](INSTALLATION.md), [Windows walkthrough](WINDOWS_DEMO.md) and SHA-256 asset installer. The user verified the earlier baseline on Windows. The updated replay and viewer passed Linux checks listed in the [test report](TEST_REPORT.md). |
| 10 · ASP.NET and SQL integration | Read-only endpoints verify existing lot/slot IDs. No new occupancy table or production schema migration. JWT policies apply to business endpoints and preserve anonymous physical observation reads. |
| 10 · Live React counts, times, connection and map | Browser checks cover the current driver dashboard and provider lot creation. |
| 10 · Separate reservation and physical occupancy state | Signed-in time-window selection and separate reservation outlines. Guests receive geometry and physical observations alone. SQL tests cover overlap and ownership. Chromium exercised all nine combinations of the three physical and three booking states. |
| S4 · Individual space management and booking | Provider adds or edits a space in an owned lot, preserving IDs and history. Driver can reserve a specific name using the existing reservation transaction. SQL verified one successful claim among three concurrent requests for the same space. Browser verified its name in the map and reservation. |
| Windows · Launcher arguments | `Prepare` and `Viewer` use explicit argument arrays. A PowerShell regression exercised both Windows and Linux argument vectors. These vectors were simulated on Linux. |
| Demonstration · Additional parking footage | Intel Garage and MEVA Campus were decoded and checked with independently drawn polygons and pinned file hashes. [Video sources](VIDEO_SOURCES.md). |
| Demonstration · Local vision viewer | The owner can see the published frame in React with explicit loopback opt-in. The original masking and whole-frame detail reduction protect both local viewers. Images are withheld on privacy errors, disconnection, stale publication and mismatched frames. Anonymous monitoring displays geometry. |
| 11 · Processing and privacy unit tests | Frame validity, ordering, masked cores, startup failure, coverage safeguards and invalid redactor output. |
| 11 · Schema, mappings and cadence tests | JSON Schema root array, GeoJSON FeatureCollection, invalid calibration, steady and skipped ticks, and measured gaps in both Docker modes. |
| 11 · Camera interruption, expiry and recovery | RTSP loopback interruption and restart, edge stop/start through the API. Vendor camera pilot remains open. |
| 11 · API, SQL, frontend and Docker regression | [Test report](TEST_REPORT.md) records the prior runs, with the [final report](FINAL_REPORT.md) recording final API security, SQL, Chromium and container tests. |
| 11 · No sensitive information in public files | Source sentinels, geometry-only SVG, strict JSON parser and output-directory tests. |
| 12 · Source, README, AGENTS and installation/user guides | Delivered in the repository. [Repository entry point](../README.md). |
| 12 · Architecture, traceability, privacy and API docs | Checkout contains updated current docs and dated test results. |
| 12 · Docker demo, limitations, future work and defense | [Docker guide](DOCKER_DEPLOYMENT.md), [defense guide](DEFENSE_GUIDE.md), [Windows demo](WINDOWS_DEMO.md) and [source transfer instructions](DELIVERY.md). |
| 13 · Actual changes, maintained plan/status and reports | Feature checkout contains source and tests. [Project status](PROJECT_STATUS.md) records remaining deployment validations. |
