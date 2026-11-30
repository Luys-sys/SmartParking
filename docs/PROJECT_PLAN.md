# S5 implementation plan

| Phase | Deliverable | Verification gate |
| --- | --- | --- |
| 1. Audit | Survey source, inspect SQL export, check available toolchains | Baseline build and lint, retry SQL using a fresh configured instance |
| 2. Design | Edge pipeline, typed contract and read-only integration | Review failure states, data boundaries and ID mapping |
| 3–4. Edge and semantics | Edge privacy redaction, ONNX vehicle inference, polygon classification and schema | Exercise the actual models and validate output with real local video |
| 5–6. Orchestration | Fixed-rate 15-second publication, GeoJSON, health and Docker | Measure publication cadence, test disconnect/recovery and run container |
| 7. Application | ASP.NET snapshot reader and React live occupancy map | Validate SQL inventory joins, ageing and existing workflows |
| 8–9. Delivery | Repeatable tests, installation, use and defense material | Record passing, blocked and unexecuted tests separately |

The quality phase compares privacy detectors on pinned annotated inputs, reviews security and repository history, and reruns the local and Windows-oriented demo workflow.

Prioritize local inference and a privacy-safe snapshot independently of SQL Server. Use sample assets for the demo and an operator-supplied calibration for each deployed camera.
