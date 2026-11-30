# Windows installation and demonstration

Use Windows 11 x64, Docker Desktop in Linux-container mode with WSL 2, PowerShell 7.4+, Python 3.12 x64, .NET 8 SDK, Node.js 24 LTS and FFmpeg on PATH. Use the completed feature checkout or a verified source-only ZIP. The models and demo video are downloaded separately and checked against pinned SHA-256 values. [Source transfer and checksums](DELIVERY.md)

Run these checks in PowerShell from the source root.

```powershell
docker info --format '{{.OSType}}'
docker compose version
py -3.12 --version
dotnet --list-sdks
node --version
ffmpeg -version
```

Docker should report `linux`. Use a fresh demo project if you want the sample calibration to match IDs 1, 2 and 3. The script defaults to project `smartparking-s5-win`, SQL port 11433, API port 5015 and Vite port 5173. Keep the same `-Project`, `-SqlPort` and `-ApiPort` values across the three steps when deviating from defaults. If local script policy blocks the downloaded script, inspect it and verify the source ZIP before unblocking that one file.

## Terminal 1 · Fetch assets and start the edge

```powershell
pwsh -NoProfile -File .\scripts\start-windows-demo.ps1 -Step Prepare
docker compose -p smartparking-s5-win ps
Get-Content .\work\s5\smartparking-s5-win-public\occupancy.json -Raw |
    ConvertFrom-Json | Format-Table slotId,occupancy,processingStatus,publishedAt
```

The helper prepares the 80-second demonstration clip and starts the Linux container. A fresh worker can report `waiting` at its first publication. The intentionally dark test segment reports `invalid_frame` and `unknown`. Wait up to a full clip cycle to see all three states. The local output directory holds the array, GeoJSON and geometry-only SVG.

## Terminal 2 · Start disposable SQL Server and the API

```powershell
pwsh -NoProfile -File .\scripts\start-windows-demo.ps1 -Step Api
```

The helper creates a labeled, loopback-only disposable SQL Server container or checks an existing matching one. It initializes the schema when needed, generates a fresh random JWT signing key in the API process environment and keeps the API in the terminal. Restarting the API via this helper generates a new key and invalidates previously issued demo sessions.

## Terminal 3 · Start React

```powershell
pwsh -NoProfile -File .\scripts\start-windows-demo.ps1 -Step Web
```

Open `http://localhost:5173` to see **Smart Parking Live Monitoring**. Choose **Sign in**, then **Register**. Create a **Parking Provider** account, sign in and create one lot with three spaces. Sign out and register a separate **Driver** account. Add a demo vehicle and reserve a future slot. Both dashboards link to **Live Monitoring**. On a fresh database, the lot and three slots have the IDs referenced by the included calibration. For a prepopulated database, use its actual lot and slot IDs in a copied calibration. [Inventory lookup](INSTALLATION.md#sql-server-and-the-application)

Follow the demonstration guide for the order of checks, JSON and GeoJSON commands, outage and recovery, and an optional actual loopback RTSP interruption. [Demonstration walkthrough](DEMONSTRATION.md)

To stop, press Ctrl+C in the API and frontend terminals, then run:

```powershell
docker compose -p smartparking-s5-win stop edge
docker stop smartparking-s5-win-sql
```

These commands preserve the disposable SQL data. Select a new project and an available SQL port to start with empty inventory. Optional literal cron mode runs the same edge worker using the cron Compose overlay. [Cron configuration](CRON.md)

The application and Linux containers were validated in the Linux workspace. PowerShell 7 on Linux parsed the launcher and ran its Prepare and Api steps. Windows host execution, Docker Desktop integration on that host and any real camera remain separate verification steps.
