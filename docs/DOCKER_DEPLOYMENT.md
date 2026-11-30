# Docker edge operation

The edge image runs independently of ASP.NET and SQL Server. It uses OpenCV and ONNX Runtime on CPU, an unprivileged process, read-only assets and calibration, and one writable output directory. Compose drops Linux capabilities and allocates neither a public port nor a camera preview service. The application API may read the generated JSON from the host.

## Prepare and run

From the project root on Linux or macOS:

```bash
python3 scripts/fetch-edge-assets.py
mkdir -p work/s5/public
docker compose -p smartparking-s5 up -d --build edge
docker compose -p smartparking-s5 ps
```

Use `EDGE_UID` and `EDGE_GID` when the default Linux container user cannot read the private inputs or write the output. The assignment demonstration uses a checked clip and Docker Desktop on Windows. [Windows guide](WINDOWS_DEMO.md), [demonstration](DEMONSTRATION.md)

## Select a scheduler

The default Python scheduler uses fixed 15-second monotonic deadlines. For literal cron, choose an unused output directory and a distinct project name.

```bash
mkdir -p work/s5/cron-public
EDGE_PUBLIC_DIR=./work/s5/cron-public docker compose -p smartparking-s5-cron \
  -f compose.yaml -f compose.cron.yaml up -d --build edge
```

Cron publishes at UTC seconds 00, 15, 30 and 45. Use one writer for each directory. The API still reads the same JSON array and applies the same expiry rules in either mode. [Cron operation and verification](CRON.md)

## Connect an authorized RTSP camera

Put the RTSP URL in a private file outside the output directory, readable only by the container user or deployment account. Supply a calibration tied to the actual camera image dimensions and inventory IDs. In the host shell set these file paths only.

```bash
export EDGE_RTSP_SECRET=./work/s5/private/camera-source.txt
export EDGE_CONFIG_FILE=./work/s5/private/camera-calibration.json
docker compose -p smartparking-s5 -f compose.yaml -f compose.rtsp.yaml up -d --build edge
```

Use a restricted camera network and a private mount for credentials. Restrict host access to the output folder to the edge writer and the API or operator. Configure one automatic restart policy per service. Health indicates recent publication. Use `connectionStatus`, `processingStatus` and `freshness` to distinguish usable observations from loss of the camera. The files contain only semantic observations and a schematic.

Configure log rotation outside the container and protect the host against untrusted writers or dump collection. Document camera authorization, retention and physical validation before a pilot. [Privacy controls](PRIVACY.md)
