# Requirements traceability

| Assignment requirement | Implementation | Evidence |
| --- | --- | --- |
| Preserve the existing app and develop on a feature branch | Legacy app and SQL model remain the foundation. S5 adds a read-only controller and live card. Repository workflow is described in `AGENTS.md`. | [Audit](REPOSITORY_AUDIT.md), API regression |
| Capture live RTSP and local video | `edge/parking_edge/capture.py` uses the FFmpeg backend with timeouts, retries and local video looping. | Capture retry test, recorded video run, loopback RTSP disconnect/recovery |
| Detect and blur faces and plates before occupancy | `Redactor` runs two cascades and blurs the detected areas in a private frame before vehicle inference. | Redaction ordering and error tests, model checks |
| Detect vehicles and classify each slot | `Vehicles`, `Pipeline` and `classify` implement YOLOX inference and covered-area thresholds. | Three-state unit test and model execution on the recorded clip |
| Configurable calibration, semantic fields and geospatial mapping | `edge/config/demo.json`, `config.py` and `edge/occupancy.schema.json` define the inputs and public contract. GeoJSON uses explicit coordinates. | Schema and geometric mapping checks |
| Privacy taxonomy and data retention | [Privacy and compliance design](PRIVACY.md), [semantic data dictionary](SEMANTIC_MODEL.md) and [model attribution](MODELS.md). | Allowlisted public files and privacy checks |
| Automated 15-second update and public index | `fixed_rate` schedules publication, and `publication.py` replaces latest files atomically. API provides HTTP GeoJSON and expires observations. | Cadence and stale-data tests, RTSP recovery |
| Docker delivery and independent execution | `edge/Dockerfile`, Compose, secret-file override and environment example. | Local Python and Docker Compose runs |
| Backend and frontend integration | ASP.NET occupancy validates existing inventory IDs. React shows current physical counts, timestamps and the schematic. | SQL API smoke and real browser checks |
| Tests, documentation and project defense | Test scripts, test report, setup and user guides, architecture decisions, and a defense guide. | [Test report](TEST_REPORT.md), [defense guide](DEFENSE_GUIDE.md) |
