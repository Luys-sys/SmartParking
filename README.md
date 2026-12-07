# Smart Parking Node Allocator with Privacy Preserving Visuals

SmartParking combines an ASP.NET Core 8 and SQL Server reservation application with an independent Python/OpenCV edge service. The edge service reads an RTSP stream or a local video, blurs detected faces and plates before vehicle inference, and publishes physical occupancy every 15 seconds. It publishes JSON, GeoJSON and a schematic. The React driver dashboard shows the latest observation and the camera or video connection state.

Color on the map shows physical occupancy. Signed-in Drivers and Providers can select a time window to see reservation outlines and identify their own bookings. The public map contains physical occupancy only.

The Windows launcher replays recorded video over private FFmpeg and MediaMTX RTSP with optional Supercronic scheduling. With `-WebPreview`, the Provider who owns the lot can open the masked camera snapshot next to the map on localhost. Both show the same published frame ID. The native viewer remains available. The calibrator maps polygons to existing SQL spaces. Providers can manage individual spaces and Drivers can book a named space. [Local web demonstration](docs/WINDOWS_DEMO.md) · [Recordings, calibrations and attribution](docs/VIDEO_SOURCES.md)

[Windows setup](docs/WINDOWS_DEMO.md) · [University demonstration](docs/DEMONSTRATION.md) · [Verified results and limitations](docs/FINAL_REPORT.md)

## Run the edge demonstration

From the repository root, with Python 3.12, curl and Docker Compose v2:

```bash
./scripts/fetch-edge-assets.sh
mkdir -p work/s5/public
EDGE_UID="$(id -u)" EDGE_GID="$(id -g)" docker compose -p smartparking-s5 up -d --build edge
docker compose -p smartparking-s5 ps
```

After the first 15-second interval, open `work/s5/public/parking-map.svg` or inspect `occupancy.json` and `occupancy.geojson` in that directory. The checked-in calibration uses illustrative zones and coordinates for the recorded test clip. The full demonstration, live camera setup and Docker-free commands are in the [installation and demonstration guide](docs/INSTALLATION.md).

## Project documentation

- [Repository audit](docs/REPOSITORY_AUDIT.md), [implementation plan](docs/PROJECT_PLAN.md) and [project status](docs/PROJECT_STATUS.md)
- [Architecture and data flow](docs/ARCHITECTURE.md) and [semantic model and data dictionary](docs/SEMANTIC_MODEL.md)
- [User guide](docs/USER_GUIDE.md), [API contract](docs/API.md) and [machine-readable schema](edge/occupancy.schema.json)
- [Privacy taxonomy, retention and standards](docs/PRIVACY.md) and [models and asset licenses](docs/MODELS.md)
- [Requirements traceability](docs/REQUIREMENTS.md), [test report](docs/TEST_REPORT.md) and [defense guide](docs/DEFENSE_GUIDE.md)
- [Privacy evaluation](docs/PRIVACY_EVALUATION.md), [quality report](docs/QUALITY_REPORT.md) and [security review](docs/SECURITY_REVIEW.md)

The original SmartParking application was developed by [Lusine Mkrtchyan](https://github.com/Luys-sys).

For operational instructions see the [Docker deployment guide](docs/DOCKER_DEPLOYMENT.md) and [literal cron option](docs/CRON.md). For a checked source-only ZIP and GitHub review steps, use the [delivery guide](docs/DELIVERY.md).
