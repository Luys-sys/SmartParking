#Requires -Version 7.4
[CmdletBinding()]
param(
    [Parameter(Mandatory)]
    [ValidateSet('Prepare', 'Api', 'Web', 'PauseReplay', 'ResumeReplay', 'Viewer', 'Calibrate')]
    [string]$Step,

    [switch]$Replay,
    [switch]$Cron,
    [switch]$LocalViewer,
    [switch]$WebPreview,

    [ValidateSet('Traffic', 'Garage', 'Campus')]
    [string]$Clip = 'Traffic',

    [string]$Calibration,
    [string]$Recording,

    [ValidatePattern('^[a-z0-9][a-z0-9-]{1,39}$')]
    [string]$Project = 'smartparking-s5-win',

    [ValidateRange(1024, 65535)]
    [int]$SqlPort = 11433,

    [ValidateRange(1024, 65535)]
    [int]$ApiPort = 5015,

    [ValidateRange(1024, 65535)]
    [int]$PreviewApiPort = 5017,

    [ValidateRange(1024, 65535)]
    [int]$EdgePreviewPort = 8877
)

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$sqlName = "$Project-sql"
$publicDirectory = Join-Path $root "work/s5/$Project-public"
$sqlImage = 'mcr.microsoft.com/mssql/server@sha256:4525e3efac9f3e241cb003bb2ff2a82818b502f37e12049d788b1a9fa7e13b7f'
$savedEnvironment = @{}
$composeArgs = @('compose', '--env-file', '.env.example', '-p', $Project)
$replayArgs = $composeArgs + @('-f', 'compose.yaml', '-f', 'compose.rtsp.yaml', '-f', 'compose.replay.yaml')
$replaySource = Join-Path $root "work/s5/$Project-replay.private"
$bridgeKeyPath = Join-Path $root "work/s5/$Project-web-preview.private"

function Invoke-Native([string]$Program, [string[]]$CommandArgs) {
    & $Program @CommandArgs
    if ($LASTEXITCODE -ne 0) {
        throw "$Program exited with status $LASTEXITCODE."
    }
}

function Set-DemoEnvironment([string]$Name, [string]$Value) {
    if (-not $savedEnvironment.ContainsKey($Name)) {
        $savedEnvironment[$Name] = [Environment]::GetEnvironmentVariable($Name, 'Process')
    }
    [Environment]::SetEnvironmentVariable($Name, $Value, 'Process')
}

function Get-PreviewBridgeKey([switch]$Create) {
    if ($Create -and -not (Test-Path -LiteralPath $bridgeKeyPath)) {
        $key = [Convert]::ToBase64String([Security.Cryptography.RandomNumberGenerator]::GetBytes(32))
        $key = $key.Replace('+', '-').Replace('/', '_').Replace('=', '')
        $bytes = [Text.Encoding]::ASCII.GetBytes($key)
        $options = [IO.FileStreamOptions]::new()
        $options.Mode = [IO.FileMode]::CreateNew
        $options.Access = [IO.FileAccess]::Write
        if ($IsWindows) {
            $bytes = [Security.Cryptography.ProtectedData]::Protect($bytes, $null,
                [Security.Cryptography.DataProtectionScope]::CurrentUser)
        }
        else {
            $options.UnixCreateMode = [IO.UnixFileMode]::UserRead -bor [IO.UnixFileMode]::UserWrite
        }
        $file = [IO.FileStream]::new($bridgeKeyPath, $options)
        try {
            $file.Write($bytes, 0, $bytes.Length)
        }
        finally { $file.Dispose() }
    }
    if (-not (Test-Path -LiteralPath $bridgeKeyPath -PathType Leaf)) {
        throw 'Run Prepare -Replay -WebPreview with the same project before enabling the web preview.'
    }
    $bytes = [IO.File]::ReadAllBytes($bridgeKeyPath)
    if ($IsWindows) {
        $bytes = [Security.Cryptography.ProtectedData]::Unprotect($bytes, $null,
            [Security.Cryptography.DataProtectionScope]::CurrentUser)
    }
    $key = [Text.Encoding]::ASCII.GetString($bytes)
    if ($key -cnotmatch '\A[A-Za-z0-9_-]{43}\z') { throw 'Invalid local preview bridge key.' }
    return $key
}

function Invoke-DemoSql([string[]]$SqlArgs, [string]$SchemaFile) {
    $command = 'SQLCMDPASSWORD="$MSSQL_SA_PASSWORD" /opt/mssql-tools18/bin/sqlcmd -S localhost -U sa -C -b -h -1 -W "$@"'
    if ($SchemaFile) {
        $arguments = @('exec', '-i', $sqlName, 'sh', '-c', $command, 's5-sqlcmd')
        Get-Content -Raw -LiteralPath $SchemaFile | & docker @arguments
        if ($LASTEXITCODE -ne 0) {
            throw "SQL schema initialization exited with status $LASTEXITCODE."
        }
        return
    }
    Invoke-Native 'docker' (@('exec', $sqlName, 'sh', '-c', $command, 's5-sqlcmd') + $SqlArgs)
}

function Start-DemoSql {
    $container = Invoke-Native 'docker' @('container', 'ls', '-a', '--filter', "name=^/$sqlName$", '--format', '{{.Names}}')
    if ($container -eq $sqlName) {
        $owner = Invoke-Native 'docker' @('container', 'inspect', '--format', '{{index .Config.Labels "smartparking.s5.demo"}}', $sqlName)
        $ports = Invoke-Native 'docker' @('container', 'inspect', '--format', '{{json (index .HostConfig.PortBindings "1433/tcp")}}', $sqlName)
        $bindings = @(ConvertFrom-Json -InputObject $ports)
        if ($owner -ne $Project -or $bindings.Count -ne 1 -or
            $bindings[0].HostIp -ne '127.0.0.1' -or $bindings[0].HostPort -ne "$SqlPort") {
            throw "The existing container $sqlName does not match this demo's label and loopback port. Use a different -Project and -SqlPort."
        }
        $running = Invoke-Native 'docker' @('container', 'inspect', '--format', '{{.State.Running}}', $sqlName)
        if ($running -ne 'true') {
            Invoke-Native 'docker' @('container', 'start', $sqlName) | Out-Null
        }
        # Keep the existing demo password in memory without echoing it.
        $password = Invoke-Native 'docker' @('exec', $sqlName, 'printenv', 'MSSQL_SA_PASSWORD')
    }
    else {
        $password = 'S5!Aa' + [Convert]::ToBase64String([Security.Cryptography.RandomNumberGenerator]::GetBytes(32))
        Set-DemoEnvironment 'MSSQL_SA_PASSWORD' $password
        Invoke-Native 'docker' @('run', '-d', '--name', $sqlName, '--label', "smartparking.s5.demo=$Project",
            '-e', 'ACCEPT_EULA=Y', '-e', 'MSSQL_PID=Developer', '-e', 'MSSQL_SA_PASSWORD',
            '-p', "127.0.0.1:${SqlPort}:1433", $sqlImage) | Out-Null
    }

    if ([string]$password -cnotmatch '^S5!Aa[A-Za-z0-9+/]{43}=$') {
        throw "The database password does not have the expected demo format."
    }

    Write-Host "Waiting for the disposable SQL Server container $sqlName..."
    $ready = $false
    for ($attempt = 0; $attempt -lt 60; $attempt++) {
        try {
            Invoke-DemoSql @('-Q', 'SET NOCOUNT ON; SELECT 1;') 2>$null | Out-Null
            $ready = $true
            break
        }
        catch {
            Start-Sleep -Seconds 2
        }
    }
    if (-not $ready) {
        throw "SQL Server did not become ready. Inspect docker logs $sqlName for local startup errors."
    }

    $schema = Invoke-DemoSql @('-Q', "SET NOCOUNT ON; SELECT CASE WHEN OBJECT_ID(N'smartparking_management.dbo.Reservation', N'U') IS NULL THEN 0 ELSE 1 END;")
    if (@($schema) -contains '0') {
        Invoke-DemoSql -SchemaFile 'database/bootstrap.sql'
    }
    elseif (@($schema) -notcontains '1') {
        throw "SQL Server did not report a recognizable demo schema."
    }

    $connection = "Server=127.0.0.1,$SqlPort;Database=smartparking_management;User ID=sa;Password=$password;Encrypt=True;TrustServerCertificate=True"
    Set-DemoEnvironment 'ConnectionStrings__DefaultConnection' $connection
}

Push-Location $root
try {
    switch ($Step) {
        'Prepare' {
            if (($WebPreview -or $LocalViewer) -and -not $Replay) {
                throw 'WebPreview and LocalViewer require recorded RTSP replay.'
            }
            if ($Recording -and (-not $Calibration -or -not $Replay)) {
                throw 'A custom recording requires -Calibration and -Replay.'
            }
            $dockerOs = Invoke-Native 'docker' @('info', '--format', '{{.OSType}}')
            if ($dockerOs -ne 'linux') {
                throw 'Switch Docker Desktop to Linux containers before continuing.'
            }
            $python = if ($IsWindows) { 'py' } else { 'python3' }
            $pyArgs = @(if ($IsWindows) { '-3.12' })
            Invoke-Native $python ($pyArgs + @('scripts/fetch-edge-assets.py', '--clip', $Clip))
            $profile = Invoke-Native $python ($pyArgs + @('scripts/demo_recordings.py', $Clip)) | ConvertFrom-Json
            $filename = $profile.filename
            if ($Clip -eq 'Traffic' -and -not $Calibration) {
                Invoke-Native $python ($pyArgs + @('scripts/prepare-defense-video.py', '--demo-cycle'))
                $filename = 'defense-demo-v3.mp4'
            }
            New-Item -ItemType Directory -Force $publicDirectory | Out-Null
            $configPath = if ($Calibration) { (Resolve-Path -LiteralPath $Calibration).Path }
                else { "./edge/config/$($profile.calibration)" }
            Set-DemoEnvironment 'EDGE_ASSETS_DIR' './work/s5/assets'
            Set-DemoEnvironment 'EDGE_CONFIG_FILE' $configPath
            Set-DemoEnvironment 'EDGE_PUBLIC_DIR' "./work/s5/$Project-public"
            Set-DemoEnvironment 'PARKING_SOURCE' "/assets/$filename"
            Set-DemoEnvironment 'PARKING_SOURCE_FILE' ''
            Set-DemoEnvironment 'PARKING_PUBLISH_SECONDS' '15'
            Set-DemoEnvironment 'PARKING_PROCESS_SECONDS' '1'
            Set-DemoEnvironment 'PARKING_STALE_SECONDS' '30'
            Set-DemoEnvironment 'PARKING_VEHICLE_SCORE' '0.35'
            Set-DemoEnvironment 'PARKING_FACE_CASCADE' ''
            Set-DemoEnvironment 'PARKING_PLATE_CASCADE' ''
            $edgeOptions = @(if ($Cron) { '-f'; 'compose.cron.yaml' }
                if ($LocalViewer -or $WebPreview) { '-f'; 'compose.viewer.yaml' }
                if ($WebPreview) { '-f'; 'compose.web-preview.yaml' })
            if ($WebPreview) {
                Set-DemoEnvironment 'EDGE_WEB_PREVIEW_TOKEN' (Get-PreviewBridgeKey -Create)
                Set-DemoEnvironment 'EDGE_WEB_PREVIEW_PORT' "$EdgePreviewPort"
            }
            if ($Replay) {
                [IO.File]::WriteAllText($replaySource, 'rtsp://replay-server:8554/recording')
                Set-DemoEnvironment 'EDGE_RTSP_SECRET' $replaySource
                $replayVideo = if ($Recording) { (Resolve-Path -LiteralPath $Recording).Path }
                    else { "./work/s5/assets/$filename" }
                Set-DemoEnvironment 'EDGE_REPLAY_VIDEO' $replayVideo
                Invoke-Native 'docker' ($replayArgs + $edgeOptions + @('up', '-d', '--build', 'edge', 'replay-publisher'))
            }
            else {
                if (Test-Path -LiteralPath $replaySource -PathType Leaf) {
                    Set-DemoEnvironment 'EDGE_RTSP_SECRET' $replaySource
                    Invoke-Native 'docker' ($replayArgs + @('stop', 'replay-publisher', 'replay-server'))
                }
                $fileArgs = @(if ($Cron) { '-f'; 'compose.yaml'; $edgeOptions })
                Invoke-Native 'docker' ($composeArgs + $fileArgs + @('up', '-d', '--build', 'edge'))
            }
            Write-Host "Public output directory $publicDirectory"
        }
        { $_ -in 'PauseReplay', 'ResumeReplay' } {
            if (-not (Test-Path -LiteralPath $replaySource -PathType Leaf)) {
                throw 'Run Prepare -Replay with the same project before controlling the replay.'
            }
            Set-DemoEnvironment 'EDGE_RTSP_SECRET' $replaySource
            $action = if ($Step -eq 'PauseReplay') { 'stop' } else { 'start' }
            Invoke-Native 'docker' ($replayArgs + @($action, 'replay-publisher'))
        }
        'Api' {
            if (-not (Test-Path -LiteralPath $publicDirectory -PathType Container)) {
                throw 'Run the Prepare step before starting the API.'
            }
            if ($WebPreview) {
                Set-DemoEnvironment 'LocalPreview__BridgeToken' (Get-PreviewBridgeKey)
                Set-DemoEnvironment 'LocalPreview__Enabled' 'true'
                Set-DemoEnvironment 'LocalPreview__ApiPort' "$ApiPort"
                Set-DemoEnvironment 'LocalPreview__Port' "$PreviewApiPort"
                Set-DemoEnvironment 'LocalPreview__EdgePort' "$EdgePreviewPort"
            }
            else { Set-DemoEnvironment 'LocalPreview__Enabled' 'false' }
            Start-DemoSql
            $jwt = [Convert]::ToBase64String([Security.Cryptography.RandomNumberGenerator]::GetBytes(32))
            Set-DemoEnvironment 'Jwt__SigningKey' $jwt
            Set-DemoEnvironment 'Occupancy__SnapshotPath' (Join-Path $publicDirectory 'occupancy.json')
            Set-DemoEnvironment 'ASPNETCORE_ENVIRONMENT' 'Production'
            Write-Host "Starting the demo API on http://localhost:$ApiPort. Press Ctrl+C to stop the API."
            $apiArguments = @('run', '--project', 'SmartParking.API', '--no-launch-profile')
            if (-not $WebPreview) { $apiArguments += @('--urls', "http://localhost:$ApiPort") }
            Invoke-Native 'dotnet' $apiArguments
        }
        'Web' {
            Set-Location 'smartparking-web'
            $npm = if ($IsWindows) { 'npm.cmd' } else { 'npm' }
            Invoke-Native $npm @('ci')
            Set-DemoEnvironment 'VITE_API_BASE_URL' "http://localhost:$ApiPort/api"
            $browserPreviewUrl = if ($WebPreview) { "http://localhost:$PreviewApiPort" } else { '' }
            Set-DemoEnvironment 'VITE_S5_PREVIEW_ORIGIN' $browserPreviewUrl
            Write-Host 'Open http://localhost:5173 after Vite starts.'
            Invoke-Native $npm @('run', 'dev', '--', '--host', 'localhost')
        }
        'Viewer' {
            $python = if ($IsWindows) { 'py' } else { 'python3' }
            $pyArgs = @(if ($IsWindows) { '-3.12' })
            Invoke-Native $python ($pyArgs + @('scripts/local-vision-demo.py', '--project', $Project))
        }
        'Calibrate' {
            $venv = Join-Path $root 'work/s5/viewer-venv'
            $pythonPart = if ($IsWindows) { 'Scripts/python.exe' } else { 'bin/python' }
            $viewerPython = Join-Path $venv $pythonPart
            if (-not (Test-Path -LiteralPath $viewerPython -PathType Leaf)) {
                if ($IsWindows) { Invoke-Native 'py' @('-3.12', '-m', 'venv', $venv) }
                else { Invoke-Native 'python3' @('-m', 'venv', $venv) }
            }
            Invoke-Native $viewerPython @('-m', 'pip', 'install', '-r', 'edge/requirements.txt')
            Invoke-Native $viewerPython @('scripts/calibrate-parking.py', '--api-port', "$ApiPort")
        }
    }
}
finally {
    foreach ($entry in $savedEnvironment.GetEnumerator()) {
        [Environment]::SetEnvironmentVariable($entry.Key, $entry.Value, 'Process')
    }
    Pop-Location
}
