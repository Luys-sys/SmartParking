# Windows installation and demonstration

Use Windows 11 x64, Docker Desktop in Linux-container mode with WSL 2, PowerShell 7.4+, Python 3.12 x64, .NET 8 SDK, Node.js 24 LTS and FFmpeg on PATH. Use the completed feature checkout or a verified source-only ZIP. The models and demo video are downloaded separately and checked against pinned SHA-256 values. [Source transfer and checksums](DELIVERY.md)

## Update an existing working installation

Stop the old API and React commands with Ctrl+C in their terminals. Keep Docker Desktop running. Run the new commands from the same project directory and use the same `-Project`, `-SqlPort` and `-ApiPort` values you used before. The launcher reuses the labeled SQL container and existing schema. It keeps `work/s5` assets and uses the existing public output directory.

For a Git checkout, from the existing project directory run `git status --short`, then `git switch feature/s5-privacy-parking` and `git pull --ff-only origin feature/s5-privacy-parking`. Keep a copy of any tracked files you customized before applying upstream changes. If Git reports an overlap, preserve your local edits and resolve that overlap before starting the demo.

For an installation originally extracted from a ZIP, download **Code → Download ZIP** on the feature branch. With the existing project as the current directory, overlay the new source from a fresh staging directory. The command preserves local settings, the existing calibration and runtime data.

```powershell
$zip = "$env:USERPROFILE\Downloads\SmartParking-feature-s5-privacy-parking.zip"
$stage = Join-Path $env:TEMP ('SmartParking-update-' + [guid]::NewGuid())
Expand-Archive -LiteralPath $zip -DestinationPath $stage
$source = (Get-ChildItem -LiteralPath $stage -Directory | Select-Object -First 1).FullName
robocopy $source (Get-Location).Path /E /XD work .git .venv node_modules bin obj dist /XF .env demo.json appsettings.json appsettings.Development.json
if ($LASTEXITCODE -ge 8) { throw 'SmartParking source copy failed' }
```

Keep the SQL and edge resources by avoiding volume removal and Docker cleanup commands during the update. `Prepare` may recreate the edge service to install the updated image and configuration. Keep the existing calibration JSON and pass it explicitly using `-Calibration` if you previously used a custom path.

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

## Terminal 1 · Start the recorded RTSP demonstration

```powershell
pwsh -NoProfile -File .\scripts\start-windows-demo.ps1 -Step Prepare -Replay
docker compose -p smartparking-s5-win ps
Get-Content .\work\s5\smartparking-s5-win-public\occupancy.json -Raw |
    ConvertFrom-Json | Format-Table slotId,occupancy,processingStatus,publishedAt
```

The helper prepares the 80-second demonstration clip. FFmpeg loops it over actual TCP RTSP to MediaMTX, and OpenCV consumes that stream inside Docker. No RTSP ports are published on the host. The dashboard labels the source **Recorded RTSP Replay**. Wait up to a full clip cycle for all three states. The intentionally dark interval reports `invalid_frame` and `unknown`. Omit `-Replay` to run directly from a file.

For additional footage, use `-Step Prepare -Replay -Clip Garage` or `-Step Prepare -Replay -Clip Campus`. Each uses its own camera calibration and the same three demo SQL slot IDs. Put a remapped calibration under `work/s5` and pass `-Calibration .\work\s5\my-camera.json` when your IDs differ. [Sources and usage conditions](VIDEO_SOURCES.md)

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

On an upgraded installation, sign in with your existing accounts and reuse your lot. On the signed-in monitor, choose **Window start** and **Window end**, then **Show reservations**. Physical colors remain current. A dashed outline marks **Reserved** and a solid purple outline marks **Your reservation**. After a new booking, the Driver map selects that booking's window automatically.

## Interrupt the stream and open the local viewer

```powershell
pwsh -NoProfile -File .\scripts\start-windows-demo.ps1 -Step PauseReplay
# Wait for Reconnecting and Unknown in Live Monitoring.
pwsh -NoProfile -File .\scripts\start-windows-demo.ps1 -Step ResumeReplay
# Wait for a new timestamp, Connected, and a valid observation.
pwsh -NoProfile -File .\scripts\start-windows-demo.ps1 -Step Viewer -Clip Garage
```

Run `Prepare` for the viewer clip before opening it. Ensure the Python installer included Tcl/Tk, checked with `py -3.12 -m tkinter`. The viewer installs its Python dependencies into `work/s5/viewer-venv` and opens a native window. It samples the original chosen recording, independently of the replay clock. It reduces whole-frame detail and covers the padded privacy regions before display. Keep it on an authorized local display because face and plate detection can miss details.

Follow the demonstration guide for the order of checks, JSON and GeoJSON commands, outage and recovery, and an optional actual loopback RTSP interruption. [Demonstration walkthrough](DEMONSTRATION.md)

To stop, press Ctrl+C in the API and frontend terminals, then run:

```powershell
docker compose -p smartparking-s5-win stop edge
docker stop smartparking-s5-win-sql
```

For replay mode, also run `docker stop smartparking-s5-win-replay-publisher-1 smartparking-s5-win-replay-server-1` to stop the two replay containers. The stop commands preserve SQL data. Optional literal cron mode runs the same edge worker using the cron Compose overlay. [Cron configuration](CRON.md)

The user confirmed the earlier baseline runs on Windows. The updated stack was tested in Linux with Docker, SQL Server and Chromium. Native Windows execution of the new replay and viewer steps remains to be checked. The demonstration requires no physical camera.
