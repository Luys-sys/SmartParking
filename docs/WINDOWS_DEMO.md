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
robocopy $source (Get-Location).Path /E /XD work .git .venv node_modules bin obj dist /XF .env demo.json intel-garage.json meva-campus.json appsettings.json appsettings.Development.json
if ($LASTEXITCODE -ge 8) { throw 'SmartParking source copy failed' }
```

Keep the SQL and edge resources by avoiding volume removal and Docker cleanup commands during the update. `Prepare` may recreate the edge service to install the updated image and configuration. The copy preserves the three existing calibration profiles. Keep any other customized tracked files in a separate backup and pass your custom calibration explicitly using `-Calibration`.

Run these checks in PowerShell from the source root.

```powershell
docker info --format '{{.OSType}}'
docker compose version
py -3.12 --version
dotnet --list-sdks
node --version
ffmpeg -version
```

Docker should report `linux`. The script defaults to project `smartparking-s5-win`, SQL port 11433, API port 5015 and Vite port 5173. The opt-in browser preview uses loopback ports 5017 for ASP.NET and 8877 for the masked edge output. If you override `-PreviewApiPort`, pass the same value to **Api** and **Web**. An override of `-EdgePreviewPort` must match in **Prepare** and **Api**. Reuse the same project, SQL and API port settings from your working installation. If local script policy blocks the downloaded script, inspect it and verify the ZIP before unblocking that one file.

## Terminal 1 · Start the recorded RTSP demonstration

```powershell
pwsh -NoProfile -File .\scripts\start-windows-demo.ps1 -Step Prepare -Replay -Cron -WebPreview -Clip Garage
docker compose -p smartparking-s5-win ps
Get-Content .\work\s5\smartparking-s5-win-public\occupancy.json -Raw |
    ConvertFrom-Json | Format-Table slotId,occupancy,processingStatus,publishedAt,frameId
```

This command loops the continuous Intel Garage clip over private TCP RTSP through MediaMTX. OpenCV consumes that stream, and Supercronic publishes on UTC quarter-minute boundaries. The dashboard labels it **Recorded RTSP Replay**. The optional edge bridge is bound to loopback and exposes one read-only endpoint with a randomly generated key kept under `work/s5`. Windows protects the key for the current Windows account, so use that same account for **Prepare** and **Api**. Use only recordings you are authorized to process. To disable the browser preview, rerun all three steps without `-WebPreview`. Add `-LocalViewer` to **Prepare** if you only want the native fallback.

Use `-Clip Campus` to switch to the MEVA campus footage. Each stock calibration assumes lot 1 and spaces 1–3. On a different inventory, create a matching calibration through the tool below. Garage and Campus stock profiles omit geographic points. [Sources and usage conditions](VIDEO_SOURCES.md)

## Terminal 2 · Start SQL Server and the API

```powershell
pwsh -NoProfile -File .\scripts\start-windows-demo.ps1 -Step Api -WebPreview
```

The helper creates a labeled, loopback-only disposable SQL Server container or checks an existing matching one. It initializes the schema when needed, generates a fresh random JWT signing key in the API process environment and keeps the API in the terminal. Restarting the API via this helper generates a new key and invalidates previously issued demo sessions.

## Terminal 3 · Start React

```powershell
pwsh -NoProfile -File .\scripts\start-windows-demo.ps1 -Step Web -WebPreview
```

Open `http://localhost:5173` to see **Smart Parking Live Monitoring**. Choose **Sign in**, then **Register**. Create a **Parking Provider** account, sign in and create one lot with three spaces. Sign out and register a separate **Driver** account. Add a demo vehicle and reserve a future slot. Both dashboards link to **Live Monitoring**. On a fresh database, the lot and three slots have the IDs referenced by the included calibration. For a prepopulated database, use its actual lot and slot IDs in a copied calibration. [Inventory lookup](INSTALLATION.md#sql-server-and-the-application)

On an upgraded installation, sign in with your existing accounts and reuse your lot. On the signed-in monitor, choose **Window start** and **Window end**, then **Show reservations**. Physical colors remain current. A dashed outline marks **Reserved** and a solid purple outline marks **Your reservation**. After a new booking, the Driver map selects that booking's window automatically.

For the **Camera feed**, open `http://localhost:5173/monitoring` on the same computer, signed in as the Provider who owns the monitored lot. Compare the frame to **Feed status** and the live map. The preview shows one masked snapshot per 15-second publication. It blanks when the stream or processing is unavailable, when the publication expires, or when its frame does not match the map. **Fullscreen** expands the preview. A missing image with valid occupancy readings can indicate an ownership, calibration or startup flag mismatch. Keep the preview off forwarded ports, hosted web previews and network-facing reverse proxies. Redaction can miss details.

In the Provider dashboard use **Manage spaces** on a lot to add, rename or take an individual space out of service. Existing space IDs and reservations are retained. In the Driver dialog choose a named **Parking space**, enter the date and time, and confirm. If someone books it first, select a different space or window. The existing **Any available space** option still works. No schema migration is required.

## Interrupt the stream and try the optional native viewer

```powershell
pwsh -NoProfile -File .\scripts\start-windows-demo.ps1 -Step PauseReplay
# Wait for Reconnecting and Unknown in Live Monitoring.
pwsh -NoProfile -File .\scripts\start-windows-demo.ps1 -Step ResumeReplay
# Wait for a new timestamp, Connected, and a valid observation.
pwsh -NoProfile -File .\scripts\start-windows-demo.ps1 -Step Viewer
```

The browser demonstration needs only the three terminals above. For the native fallback, ensure Python includes Tcl/Tk using `py -3.12 -m tkinter`. `Prepare` must include either `-WebPreview` or `-LocalViewer`. The native viewer reads the private publication using the local Docker CLI and runs no models. Compare **Frame ID**, **Captured at** and **Last publication** under **Feed status**. Keep the view private because face and plate detection can miss details.

## Calibrate a recording against your lot

With the API running, start the native tool in another terminal:

```powershell
pwsh -NoProfile -File .\scripts\start-windows-demo.ps1 -Step Calibrate
```

Sign in as the owner, choose your lot and select an authorized fixed-view video. Choose a named SQL space, trace 3–16 vertices in boundary order, specify its dimensions and choose **Save polygon**. Repeat for the spaces in view, then save the calibration under `work/s5`. Enter longitude and latitude only when there is an explicit approved point. Label an example **illustrative** and a surveyed location **surveyed**. The tool rechecks ownership and slot IDs at save time. The schematic always uses image pixels.

```powershell
pwsh -NoProfile -File .\scripts\start-windows-demo.ps1 -Step Prepare -Replay -Cron -WebPreview -Clip Garage -Recording .\work\s5\assets\smart_parking_720p_30fps.mp4 -Calibration .\work\s5\my-camera.json
```

Use the exact recording and framing you calibrated. The edge rejects frames whose decoded dimensions differ. Start the Viewer with the same `-Project` as Prepare if you use a custom project name.

Follow the demonstration guide for the order of checks, JSON and GeoJSON commands, outage and recovery, and an optional actual loopback RTSP interruption. [Demonstration walkthrough](DEMONSTRATION.md)

To stop, press Ctrl+C in the API and frontend terminals, then run:

```powershell
docker compose -p smartparking-s5-win stop edge
docker stop smartparking-s5-win-sql
```

For replay mode, also run `docker stop smartparking-s5-win-replay-publisher-1 smartparking-s5-win-replay-server-1` to stop the two replay containers. The stop commands preserve SQL data. Optional literal cron mode runs the same edge worker using the cron Compose overlay. [Cron configuration](CRON.md)

The user confirmed the previous deployment ran on Windows. The integrated browser preview was tested on Linux with Docker, PowerShell 7 and Chromium. Its first native Windows run remains to be checked. Recorded replay needs no physical camera.
