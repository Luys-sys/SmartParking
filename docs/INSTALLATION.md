# Installation and demonstration

[Complete Windows and PowerShell walkthrough](WINDOWS_DEMO.md), [Docker deployment](DOCKER_DEPLOYMENT.md), [demonstration](DEMONSTRATION.md)

## Edge service with Docker

Use Docker Engine with Compose v2, Python 3.12 and curl. Run from the repository root.

```bash
./scripts/fetch-edge-assets.sh
mkdir -p work/s5/public
EDGE_UID="$(id -u)" EDGE_GID="$(id -g)" docker compose -p smartparking-s5 up -d --build edge
docker compose -p smartparking-s5 ps
docker compose -p smartparking-s5 logs --tail 10 edge
```

The fetch script verifies SHA-256 checksums. Compose mounts the model, recorded input and calibration read-only. The process runs as the specified user with a read-only container filesystem and a writable public directory. The health check reads the snapshot timestamp. A healthy container can be reconnecting to a camera. Use the connection state in the JSON to check the source.

If a local TLS proxy requires a custom CA bundle, supply the trusted bundle as a Docker BuildKit secret and run the prebuilt image. Substitute the bundle path for your environment.

```bash
docker build --secret id=pip_ca,src=/etc/ssl/certs/ca-certificates.crt -t smartparking-s5-edge edge
EDGE_UID="$(id -u)" EDGE_GID="$(id -g)" docker compose -p smartparking-s5 up -d --no-build edge
```

## Edge service without Docker

Use a Python 3.12 environment on Linux, macOS or WSL. Run from the repository root.

```bash
./scripts/fetch-edge-assets.sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r edge/requirements.txt
PYTHONPATH=edge PARKING_SOURCE=work/s5/assets/car-detection.mp4 python -m parking_edge
```

For another local clip, set `PARKING_SOURCE` to the file and update `PARKING_CONFIG` for its dimensions and slot polygons. For a separate output directory, set `PARKING_OUTPUT`. Run a single publisher per output directory.

## Live RTSP setup

1. Put the source URL on one line in a private file such as `work/s5/camera-url.private`. Restrict it to the edge user. Supply the source over a trusted camera network or a protected tunnel.
2. Draw strictly convex polygons for marked spaces on a privately accessed calibration frame. Save the width and height of that frame. Use the lot and slot IDs from SQL and optionally record the independently surveyed location of each space. Start from `edge/config/demo.json`. Optionally add up to 64 private `privacyMasks` polygons covering persistent pedestrian paths or fixed sensitive areas. The masks use the same pixel coordinates as slots. See the [semantic model](SEMANTIC_MODEL.md).
3. For the host process, set `PARKING_SOURCE_FILE` and `PARKING_CONFIG` to those private files. For Docker, run:

```bash
EDGE_RTSP_SECRET=./work/s5/camera-url.private EDGE_CONFIG_FILE=./work/s5/camera.json \
  EDGE_UID="$(id -u)" EDGE_GID="$(id -g)" \
  docker compose -p smartparking-s5 -f compose.yaml -f compose.rtsp.yaml up -d --build edge
```

4. Confirm the JSON shows `sourceMode: rtsp`, a connected source and fresh observations. Compare labeled spaces against ground truth with the operator. Physically block or disconnect the feed under authorized test conditions and observe unknown states and later recovery.

| Setting | Default or behavior |
| --- | --- |
| `PARKING_SOURCE_FILE` | Takes precedence over the optional `PARKING_SOURCE` environment variable. Prefer a file for authenticated RTSP. |
| `PARKING_CONFIG`, `PARKING_MODEL`, `PARKING_OUTPUT` | Host paths for the calibration, YOLOX-S ONNX file and public directory. Compose sets the corresponding container paths. |
| `PARKING_PUBLISH_SECONDS` | 15 seconds, range 0.5–300. The worker publishes one snapshot per scheduled tick. |
| `PARKING_PROCESS_SECONDS` | 1 second, range 0.1–60. This schedules latest-frame inference. |
| `PARKING_STALE_SECONDS` | 30 seconds, at least one publication interval and at most 1,800. |
| `PARKING_VEHICLE_SCORE` | 0.35, range 0.01–0.99. This is a detection score threshold. |
| `PARKING_PRIVACY_ASSETS` | Optional host directory for the pinned privacy model files. Defaults to the vehicle model directory. |
| `PARKING_FACE_CASCADE`, `PARKING_PLATE_CASCADE` | Optional paths to validated OpenCV cascade XML models. In Compose, place them in the read-only assets directory and use container paths. |
| `EDGE_UID`, `EDGE_GID`, `EDGE_ASSETS_DIR`, `EDGE_CONFIG_FILE`, `EDGE_PUBLIC_DIR` | Compose overrides for host ownership and mounts. See `.env.example`. |

## SQL Server and the application

The edge runs independently. For the full demo, use SQL Server 2022 or newer, the .NET 8 SDK and Node 22.13+ or 24. Use a fresh development database and apply `database/bootstrap.sql` once. The historical export was removed from the current tree because it contained sample identity and vehicle data. The portable bootstrap contains schema only.

Example with an isolated SQL Server 2022 Docker instance on an x86-64 host. Run from the repository root in Bash. Choose a strong local development password when prompted and keep it in the current shell.

```bash
read -rsp "Local SQL Server password: " MSSQL_SA_PASSWORD
printf '\n'
export MSSQL_SA_PASSWORD
docker run -d --name smartparking-sql -e ACCEPT_EULA=Y -e MSSQL_PID=Developer \
  -e MSSQL_SA_PASSWORD -p 127.0.0.1:11433:1433 mcr.microsoft.com/mssql/server:2022-latest
```

Wait for SQL Server to accept connections, then configure and start the API.

```bash
docker exec -i smartparking-sql sh -c \
  'export SQLCMDPASSWORD="$MSSQL_SA_PASSWORD"; exec /opt/mssql-tools18/bin/sqlcmd -S localhost -U sa -C -b' \
  < database/bootstrap.sql

export ConnectionStrings__DefaultConnection="Server=127.0.0.1,11433;Database=smartparking_management;User ID=sa;Password=${MSSQL_SA_PASSWORD};Encrypt=True;TrustServerCertificate=True"
export Occupancy__SnapshotPath="$PWD/work/s5/public/occupancy.json"
export Jwt__SigningKey="$(python3 -c 'import base64,secrets; print(base64.b64encode(secrets.token_bytes(40)).decode())')"
dotnet run --project SmartParking.API --no-launch-profile --urls http://localhost:5015
```

Keep the fresh signing key and database connection string in private process configuration. Restarting with a different key invalidates earlier sessions. This connection setup is for the local demo. Use an appropriately scoped SQL account and a verified certificate outside development. Set `Occupancy__MaxAgeSeconds` if you change the edge rate. The default is 45 seconds.

Start the frontend from a second terminal.

```bash
cd smartparking-web
npm ci
VITE_API_BASE_URL=http://localhost:5015/api npm run dev
```

Open `http://localhost:5173` to see **Smart Parking Live Monitoring**. Choose **Sign in**, then **Register**. Create a Provider account and use its dashboard to add a lot with three spaces. On an empty database these normally receive lot ID 1 and slot IDs 1, 2 and 3. On an existing database look up the actual IDs and edit the calibration before starting or restarting the edge.

```sql
SELECT l.lot_id, s.slot_id, s.slot_number
FROM dbo.ParkingLot AS l
JOIN dbo.ParkingSlot AS s ON s.lot_id = l.lot_id
ORDER BY l.lot_id, s.slot_id;
```

Register and sign in as a Driver. Confirm that the dashboard card displays the configured lot, current counts and observation time. Select **Live Monitoring** to see the public map, source and privacy status. Inspect `/api/occupancy` and `/api/occupancy/geojson` on the local API. Register a vehicle and reserve a space to demonstrate that the physical observation and reservation update independently.

## Demonstration checklist

1. Show the running edge process, the schema and the three files generated in `work/s5/public`. The public SVG is drawn entirely from geometry.
2. Show that successive `publishedAt` timestamps are 15 seconds apart. The standard clip has brief vehicle passages between publications. For a predictable classroom demonstration, use the optional excerpt below.
3. Show the React driver dashboard and GeoJSON geographic points. The supplied video shows traffic and uses illustrative regions. The recorded-source label helps distinguish the demo from a mapped parking deployment.
4. Stop the edge while leaving the API up. After the observation expiry or API publication deadline, the dashboard shows unknown occupancy. Restart the edge to restore live results.

With FFmpeg installed, create an optional 48-second input that holds three actual frames from the Intel clip for about 16 seconds each. The full cycle also appends a deliberately dark test interval, which exercises invalid-frame unknown. This allows the 15-second scheduler to publish the model's changing observations. The footage is local input and the dashboard marks its observations as recorded video.

```bash
./scripts/prepare-defense-video.sh --demo-cycle
PARKING_SOURCE=/assets/defense-demo-v3.mp4 EDGE_UID="$(id -u)" EDGE_GID="$(id -g)" \
  docker compose -p smartparking-s5 up -d --force-recreate edge
```
