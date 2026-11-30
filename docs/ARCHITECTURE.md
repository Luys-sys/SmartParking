# Architecture

```mermaid
flowchart LR
    Source["RTSP camera or local video"] --> Capture["OpenCV capture and reconnect"]
    Capture --> Buffer["Latest frame in edge memory"]
    Buffer --> Redact["Face and plate detectors and redaction"]
    Redact --> Detect["OpenCV DNN vehicle detection"]
    Detect --> Slots["Polygon overlap and slot mapping"]
    Calibration["Private camera calibration, inventory IDs and WGS84 points"] --> Slots
    Slots --> Publish["15-second scheduler"]
    Publish --> Json["Atomic occupancy JSON and GeoJSON"]
    Publish --> Map["Schematic SVG"]
    Json --> API["ASP.NET occupancy API"]
    SQL["SQL Server lot and slot IDs"] --> API
    API --> React["React driver dashboard"]
    React --> Auth["Login and JWT-authenticated app operations"]
    Auth --> SQL
```

Capture replaces a single in-memory frame at a time. Inference samples the latest frame independently of publication. It checks the calibrated dimensions, detects faces and plates in multiple views, and applies blur, opaque cores and private masks before the vehicle model runs. The pipeline accepts only a distinct redacted pixel buffer. Heavily masked spaces become unknown when there is no positive vehicle detection. Slot polygons belong to a specific image coordinate system. A separately configured WGS84 point describes each space geographically.

The publisher computes freshness at every tick and writes a latest-value snapshot. The API reads only its configured snapshot and validates each lot/slot pairing against the existing inventory. Physical observations never write to SQL Server. Browser maps use polygons and occupancy states, so no footage is required to display them.

```text
edge/                  Python capture, inference, schemas, configuration and tests
scripts/               Asset setup and integration verification
database/              Clean, portable SQL Server development bootstrap
SmartParking.API/      Authenticated inventory and reservations plus read-only occupancy
smartparking-web/     Existing React app plus live availability
docs/                  Requirements, privacy, installation, testing and defense
```

## Scheduling and storage decisions

The original assignment excerpt explicitly asks for a cron worker. The later implementation brief allows a documented equivalent, and no independent instructor ruling was supplied. The image therefore supports optional Supercronic with a six-field schedule, while the default remains the Python scheduler. A long-lived, monotonic scheduler provides equivalent recurring automation at 15-second resolution while keeping capture and the OpenCV models alive. The capture and inference threads run on their own schedule, so a blocked network read or slow inference leaves the publication loop free to emit unknown data. Missed deadlines are skipped. The worker uses fresh frame timestamps and the API independently checks publication expiry if the entire worker stops. The cron mode uses the same resident edge worker and the same public JSON array. [Cron execution and validation](CRON.md)

The local file interface allows the edge to be deployed without SQL Server. An atomic replacement gives a reader either the previous or the next complete file. Each output is replaced independently, so consumers comparing formats should use their timestamps. The ASP.NET API derives HTTP GeoJSON from the same validated JSON it uses for slot responses. It joins only existing SQL inventory IDs and avoids an occupancy table, schema changes to existing installations and database access from the camera process.

## Known limitations and future work

- The MVP runs one camera and one writer per snapshot directory. Multi-camera arbitration, duplicate-space mapping and centrally hosted aggregation need a further design.
- Rectangular detections can straddle nearby spaces. Occlusion, camera shake, lighting and small vehicles can change inference quality. A healthy worker can still report uncertain observations.
- Recorded video is a repeatable input path. The bundled traffic clip demonstrates model execution and illustrative regions. It does not establish field accuracy.
- A deployed camera and its transport need site-specific validation. Validate face and plate recall, camera latency, the chosen polygon thresholds and the reasons for false-free readings on authorized data.
- The API signs and validates short-lived JWTs and enforces account ownership at the protected endpoints. Physical availability stays anonymous and read-only. Production identity integration, key rotation and operating controls are discussed in the [security review](SECURITY_REVIEW.md).
