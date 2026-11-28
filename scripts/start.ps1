param(
    [switch]$Dev,
    [switch]$ExposeApi
)

. (Join-Path $PSScriptRoot "_common.ps1")
Update-SessionPath

if (-not (Test-Path (Join-Path $BackDir ".env"))) {
    throw "back\.env manquant : lance d'abord .\scripts\install.ps1 puis .\scripts\restore-private.ps1."
}
if (Get-PortOwners @($ApiPort, $FrontPort)) {
    throw "Popote tourne déjà (ports $ApiPort ou $FrontPort occupés). Arrête-le avec .\scripts\stop.ps1."
}

$apiHost = if ($ExposeApi) { "0.0.0.0" } else { "127.0.0.1" }
if ($ExposeApi) { $env:MCP_ALLOWED_HOSTS = Get-McpAllowedHosts }

$api = Start-Process -PassThru -NoNewWindow -WorkingDirectory $BackDir -FilePath "uv" `
    -ArgumentList "run", "uvicorn", "main:app", "--host", $apiHost, "--port", "$ApiPort"

$env:VITE_API_PROXY_TARGET = "http://127.0.0.1:$ApiPort"
Write-Urls -ExposeApi:$ExposeApi
Write-Host "Ctrl+C pour tout arrêter."

Push-Location $FrontDir
try {
    if ($Dev) {
        npm.cmd run dev -- --port $FrontPort --strictPort
    }
    else {
        Build-Front
        npm.cmd run preview -- --port $FrontPort --strictPort
    }
}
finally {
    Pop-Location
    if ($api -and -not $api.HasExited) {
        cmd.exe /c "taskkill /PID $($api.Id) /T /F >nul 2>&1"
    }
}
