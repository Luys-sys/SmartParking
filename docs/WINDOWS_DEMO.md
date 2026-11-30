# Run the complete S5 demonstration on Windows

Use Windows 11 x64, Docker Desktop in Linux-container mode with its WSL 2 backend running, PowerShell 7.4 or newer, Python 3.12 x64, the .NET 8 SDK and Node.js 24 LTS. Install FFmpeg on PATH to generate the prepared defense clip.

If moving the project to another computer, make a source ZIP from the feature checkout. This excludes ignored assets, secrets and Git history. Transfer it to Windows and extract it.

```bash
mkdir -p work/s5
git archive --format=zip --output=work/s5/SmartParking-S5-source.zip HEAD
```

Use three PowerShell terminals so the API and Vite servers can stay running. Start each terminal at the project root.

## Terminal 1 · Assets, edge and SQL Server

Confirm Docker Desktop reports Linux containers.

```powershell
docker info --format '{{.OSType}}'
docker compose version
py -3.12 --version
dotnet --list-sdks
node --version
ffmpeg -version
```

Fetch checksum-verified assets, prepare the recorded input and start the edge.

```powershell
py -3.12 .\scripts\fetch-edge-assets.py
py -3.12 .\scripts\prepare-defense-video.py
New-Item -ItemType Directory -Force .\work\s5\public | Out-Null
$env:PARKING_SOURCE = '/assets/defense-demo-v2.mp4'
docker compose -p smartparking-s5 up -d --build edge
docker compose -p smartparking-s5 ps
Get-Content .\work\s5\public\occupancy.json -Raw | ConvertFrom-Json | Format-Table slotId, occupancy, publishedAt, connectionStatus, processingStatus
```

The ordinary video works by omitting the source override. The prepared clip repeats actual recorded frames so the standard 15-second publisher can show changing states. A first snapshot can show `waiting`. Refresh the command after one scheduled publication. The edge-only demonstration is ready once the output reports `connected` and `ok`.

```powershell
Start-Process (Resolve-Path .\work\s5\public\parking-map.svg).Path
```

Create a disposable SQL Server container. The command assumes local port 11433 is free. Keep the generated password in the current terminal so the API can use it.

```powershell
$env:MSSQL_SA_PASSWORD = 'S5!Aa' + [Guid]::NewGuid().ToString('N')
docker run -d --name smartparking-s5-win-sql -e ACCEPT_EULA=Y -e MSSQL_PID=Developer -e MSSQL_SA_PASSWORD -p 127.0.0.1:11433:1433 mcr.microsoft.com/mssql/server:2022-latest
docker logs smartparking-s5-win-sql | Select-String 'ready for client connections'
```

Repeat the last command until it prints readiness, then import the schema once on the fresh database.

```powershell
docker cp .\database\bootstrap.sql smartparking-s5-win-sql:/tmp/s5-bootstrap.sql
docker exec smartparking-s5-win-sql sh -c 'SQLCMDPASSWORD=$MSSQL_SA_PASSWORD /opt/mssql-tools18/bin/sqlcmd -S localhost -U sa -C -b -i /tmp/s5-bootstrap.sql'
```

Start the API in this same terminal. The certificate exception and privileged account are for this loopback demo.

```powershell
$env:ConnectionStrings__DefaultConnection = "Server=127.0.0.1,11433;Database=smartparking_management;User ID=sa;Password=$env:MSSQL_SA_PASSWORD;Encrypt=True;TrustServerCertificate=True"
$env:Occupancy__SnapshotPath = (Join-Path (Get-Location).Path 'work\s5\public\occupancy.json')
dotnet run --project .\SmartParking.API --no-launch-profile --urls http://localhost:5015
```

## Terminal 2 · React

Use `npm.cmd` so the commands work with PowerShell's default script policy.

```powershell
Set-Location .\smartparking-web
npm.cmd ci
$env:VITE_API_BASE_URL = 'http://localhost:5015/api'
npm.cmd run dev
```

Open `http://localhost:5173`. Register as a provider, sign in and create **one lot with three spaces**. On a fresh database, the resulting lot ID is 1 and the slot IDs are 1, 2 and 3. If the database already has inventory, obtain the real IDs using the query in the installation guide and update the private calibration before restarting the edge. [Inventory query](INSTALLATION.md#sql-server-and-the-application)

Sign out and register as a driver. Sign in and locate **Live parking availability**. Show the **Recorded video** label, free and occupied counts, observation time and numbered polygons. Register a demo vehicle and reserve a space for a future time. Show the reservation and the separate physical occupancy view.

## Terminal 3 · Verify and demonstrate recovery

```powershell
(Invoke-RestMethod 'http://localhost:5015/api/occupancy') | Format-Table slotId, occupancy, observedAt, publishedAt, processingStatus, connectionStatus
Invoke-RestMethod 'http://localhost:5015/api/occupancy/geojson' | ConvertTo-Json -Depth 8
docker compose -p smartparking-s5 stop edge
```

After 45 seconds from the last publication, query the endpoint again. Expect unknown occupancy and connection, with the old publication time preserved. Start the service and check that a fresh snapshot arrives.

```powershell
docker compose -p smartparking-s5 start edge
docker compose -p smartparking-s5 ps
```

To stop the demo, press Ctrl+C in the API and Vite terminals. Then run `docker compose -p smartparking-s5 stop edge` and `docker stop smartparking-s5-win-sql`. Restart the existing SQL container with `docker start smartparking-s5-win-sql` and reuse its original password.

## Optional · Native Python edge and test suite

The SQL and frontend instructions stay the same. Install the Microsoft Visual C++ 2015–2022 x64 Redistributable for native ONNX Runtime if it is missing. Stop the Docker edge before sharing the output directory with another process.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r edge\requirements-test.txt
$env:PYTHONPATH = (Join-Path (Get-Location).Path 'edge')
$env:PARKING_SOURCE = (Join-Path (Get-Location).Path 'work\s5\assets\defense-demo-v2.mp4')
.\.venv\Scripts\python.exe -m unittest discover -s edge\tests -v
.\.venv\Scripts\python.exe -m parking_edge
```

For RTSP, use the private source-file workflow and a calibration for your camera. The application and container workflow were exercised on Linux. Windows host execution remains to be verified on a Windows machine. [Live RTSP setup](INSTALLATION.md#live-rtsp-setup)
