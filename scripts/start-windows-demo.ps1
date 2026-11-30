#Requires -Version 7.4
[CmdletBinding()]
param(
    [Parameter(Mandatory)]
    [ValidateSet('Prepare', 'Api', 'Web')]
    [string]$Step,

    [ValidatePattern('^[a-z0-9][a-z0-9-]{1,39}$')]
    [string]$Project = 'smartparking-s5-win',

    [ValidateRange(1024, 65535)]
    [int]$SqlPort = 11433,

    [ValidateRange(1024, 65535)]
    [int]$ApiPort = 5015
)

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$sqlName = "$Project-sql"
$publicDirectory = Join-Path $root "work/s5/$Project-public"
$sqlImage = 'mcr.microsoft.com/mssql/server@sha256:4525e3efac9f3e241cb003bb2ff2a82818b502f37e12049d788b1a9fa7e13b7f'
$savedEnvironment = @{}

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
            $dockerOs = Invoke-Native 'docker' @('info', '--format', '{{.OSType}}')
            if ($dockerOs -ne 'linux') {
                throw 'Switch Docker Desktop to Linux containers before continuing.'
            }
            if ($IsWindows) {
                Invoke-Native 'py' @('-3.12', 'scripts/fetch-edge-assets.py')
                Invoke-Native 'py' @('-3.12', 'scripts/prepare-defense-video.py', '--demo-cycle')
            }
            else {
                Invoke-Native 'python3' @('scripts/fetch-edge-assets.py')
                Invoke-Native 'python3' @('scripts/prepare-defense-video.py', '--demo-cycle')
            }
            New-Item -ItemType Directory -Force $publicDirectory | Out-Null
            Set-DemoEnvironment 'EDGE_ASSETS_DIR' './work/s5/assets'
            Set-DemoEnvironment 'EDGE_CONFIG_FILE' './edge/config/demo.json'
            Set-DemoEnvironment 'EDGE_PUBLIC_DIR' "./work/s5/$Project-public"
            Set-DemoEnvironment 'PARKING_SOURCE' '/assets/defense-demo-v3.mp4'
            Set-DemoEnvironment 'PARKING_SOURCE_FILE' ''
            Set-DemoEnvironment 'PARKING_PUBLISH_SECONDS' '15'
            Set-DemoEnvironment 'PARKING_PROCESS_SECONDS' '1'
            Set-DemoEnvironment 'PARKING_STALE_SECONDS' '30'
            Set-DemoEnvironment 'PARKING_VEHICLE_SCORE' '0.35'
            Set-DemoEnvironment 'PARKING_FACE_CASCADE' ''
            Set-DemoEnvironment 'PARKING_PLATE_CASCADE' ''
            Invoke-Native 'docker' @('compose', '--env-file', '.env.example', '-p', $Project, 'up', '-d', '--build', 'edge')
            Write-Host "Public output directory $publicDirectory"
        }
        'Api' {
            if (-not (Test-Path -LiteralPath $publicDirectory -PathType Container)) {
                throw 'Run the Prepare step before starting the API.'
            }
            Start-DemoSql
            $jwt = [Convert]::ToBase64String([Security.Cryptography.RandomNumberGenerator]::GetBytes(32))
            Set-DemoEnvironment 'Jwt__SigningKey' $jwt
            Set-DemoEnvironment 'Occupancy__SnapshotPath' (Join-Path $publicDirectory 'occupancy.json')
            Set-DemoEnvironment 'ASPNETCORE_ENVIRONMENT' 'Production'
            Write-Host "Starting the demo API on http://localhost:$ApiPort. Press Ctrl+C to stop the API."
            Invoke-Native 'dotnet' @('run', '--project', 'SmartParking.API', '--no-launch-profile', '--urls', "http://localhost:$ApiPort")
        }
        'Web' {
            Set-Location 'smartparking-web'
            $npm = if ($IsWindows) { 'npm.cmd' } else { 'npm' }
            Invoke-Native $npm @('ci')
            Set-DemoEnvironment 'VITE_API_BASE_URL' "http://localhost:$ApiPort/api"
            Write-Host 'Open http://localhost:5173 after Vite starts.'
            Invoke-Native $npm @('run', 'dev', '--', '--host', 'localhost')
        }
    }
}
finally {
    foreach ($entry in $savedEnvironment.GetEnumerator()) {
        [Environment]::SetEnvironmentVariable($entry.Key, $entry.Value, 'Process')
    }
    Pop-Location
}
