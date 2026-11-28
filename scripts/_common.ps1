$ErrorActionPreference = "Stop"

$script:Root = Split-Path -Parent $PSScriptRoot
$script:BackDir = Join-Path $Root "back"
$script:FrontDir = Join-Path $Root "front"
$script:LogDir = Join-Path $Root "logs"
$script:ApiPort = 8000
$script:FrontPort = 5173

function Update-SessionPath {
    $machine = [System.Environment]::GetEnvironmentVariable("Path", "Machine")
    $user = [System.Environment]::GetEnvironmentVariable("Path", "User")
    $env:Path = "$machine;$user"
}

function Get-LanAddresses {
    Get-NetIPAddress -AddressFamily IPv4 -ErrorAction SilentlyContinue |
        Where-Object {
            $_.IPAddress -notlike "127.*" -and
            $_.IPAddress -notlike "169.254.*" -and
            $_.InterfaceAlias -notmatch "vEthernet|WSL|Loopback|Bluetooth"
        } |
        Select-Object -ExpandProperty IPAddress
}

function Test-Url([string]$Url) {
    try {
        $response = Invoke-WebRequest -Uri $Url -UseBasicParsing -TimeoutSec 3
        return $response.StatusCode -eq 200
    }
    catch {
        return $false
    }
}

function Wait-Url([string]$Url, [int]$Seconds = 60) {
    for ($i = 0; $i -lt $Seconds; $i++) {
        if (Test-Url $Url) { return $true }
        Start-Sleep -Seconds 1
    }
    return $false
}

function Get-PortOwners([int[]]$Ports) {
    Get-NetTCPConnection -State Listen -LocalPort $Ports -ErrorAction SilentlyContinue |
        Select-Object -ExpandProperty OwningProcess -Unique
}

function Stop-Popote {
    $owners = @(Get-PortOwners @($ApiPort, $FrontPort))
    $workers = Get-CimInstance Win32_Process |
        Where-Object { $_.CommandLine -and ($_.CommandLine -like "*uvicorn main:app*" -or $_.CommandLine -like "*vite*--port $FrontPort*") } |
        Select-Object -ExpandProperty ProcessId
    foreach ($processId in @($owners + $workers | Sort-Object -Unique)) {
        if ($processId -and $processId -ne $PID) {
            cmd.exe /c "taskkill /PID $processId /T /F >nul 2>&1"
        }
    }
}

function Get-McpAllowedHosts {
    $hosts = @("localhost:*", "127.0.0.1:*", "$($env:COMPUTERNAME.ToLower()):*")
    foreach ($address in Get-LanAddresses) { $hosts += "${address}:*" }
    return ($hosts -join ",")
}

function Assert-Command([string]$Name, [string]$Hint) {
    if (-not (Get-Command $Name -ErrorAction SilentlyContinue)) {
        throw "$Name introuvable. $Hint"
    }
}

function Build-Front {
    Push-Location $FrontDir
    try {
        npm.cmd run build
        if ($LASTEXITCODE) { throw "La construction du front a échoué." }
    }
    finally {
        Pop-Location
    }
}

function Write-Urls([switch]$ExposeApi) {
    Write-Host ""
    Write-Host "Popote tourne :" -ForegroundColor Green
    Write-Host "  Sur ce PC        : http://localhost:$FrontPort"
    foreach ($address in Get-LanAddresses) {
        Write-Host "  Sur le téléphone : http://${address}:$FrontPort  (même réseau)"
    }
    Write-Host "  API (docs)       : http://localhost:$ApiPort/docs"
    Write-Host "  MCP pour Claude  : http://localhost:$ApiPort/mcp"
    if ($ExposeApi) {
        foreach ($address in Get-LanAddresses) {
            Write-Host "  MCP depuis un autre PC : http://${address}:$ApiPort/mcp"
        }
    }
    Write-Host ""
}
