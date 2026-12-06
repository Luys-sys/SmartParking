# Cron publication option

The original assignment description supplied in the Master Task calls for an automated cron worker to update the public geospatial index every 15 seconds. The subsequent implementation directions in the same brief permit a documented equivalent. No separately authenticated instructor clarification was provided. The project therefore includes a cron-based option for a literal demonstration and keeps its existing monotonic mode for ordinary operation.

## Run cron publication in Docker

On Windows with the existing launcher, run `pwsh -NoProfile -File .\scripts\start-windows-demo.ps1 -Step Prepare -Replay -Cron -LocalViewer -Clip Garage`. Start the API and Web with the same project as usual. This launches the continuous classroom clip and the literal scheduler. `-LocalViewer` is optional and uses only private Docker memory. [Windows walkthrough](WINDOWS_DEMO.md)

The cron build target uses Linux AMD64 or ARM64. Its Supercronic release and MIT notice are pinned and SHA-256 verified in the Docker build. Docker Desktop can run the same Linux images. [Supercronic release](https://github.com/aptible/supercronic/releases/tag/v0.2.51)

From the repository root after fetching the edge assets, assign a separate public directory to each running worker.

```bash
mkdir -p work/s5/final-cron-public
export EDGE_PUBLIC_DIR=./work/s5/final-cron-public
docker compose -p smartparking-s5-cron -f compose.yaml -f compose.cron.yaml up -d --build edge
docker compose -p smartparking-s5-cron -f compose.yaml -f compose.cron.yaml ps
docker compose -p smartparking-s5-cron -f compose.yaml -f compose.cron.yaml exec edge \
  supercronic -test /app/parking_edge/publish.crontab
python scripts/verify-edge.py work/s5/final-cron-public --updates 5
```

PowerShell can set the same bind directory using `New-Item -ItemType Directory -Force work/s5/final-cron-public` and `$env:EDGE_PUBLIC_DIR = './work/s5/final-cron-public'`. Run the Docker lines without the Bash continuation. The verification script uses the [Python environment](INSTALLATION.md) and its test dependencies. For live RTSP, append `-f compose.rtsp.yaml` and configure the private source file as described in [installation](INSTALLATION.md).

For a managed Docker builder that needs a custom TLS trust bundle, build the same image with the trusted CA supplied as a BuildKit secret, then use Compose without rebuilding. Replace the CA path with the bundle trusted by your organization's developer environment.

```bash
docker build --target cron --secret id=pip_ca,src=/etc/ssl/certs/ca-certificates.crt -t smartparking-s5-cron-edge edge
docker compose -p smartparking-s5-cron -f compose.yaml -f compose.cron.yaml up -d --no-build edge
```

## How it works

The included crontab uses a seconds-resolution expression with triggers at UTC seconds 0, 15, 30, and 45. Its shell command only signals the existing edge parent process. Capture, privacy detection, occupancy inference and the last safe observation remain resident in Python. The signal coalesces pending triggers and calls the same JSON, GeoJSON and SVG publication code used by the default mode. Supercronic and its job run with the same unprivileged UID as the edge and receive a dedicated environment containing only the PATH, UTC time zone and target process ID.

Cron mode uses wall-clock time, so clock changes or container suspension can interrupt the cadence. The default monotonic worker remains configurable and independent of wall-clock adjustments. If the cron child exits, the edge exits instead of silently publishing via a different scheduler. Container restart and normal snapshot ageing handle loss of publication. The first scheduled publication occurs at the next quarter-minute after the runner starts. This option requires no extra network service or web endpoint.
