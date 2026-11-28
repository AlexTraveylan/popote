param(
    [switch]$ExposeApi,
    [switch]$NoBuild
)

. (Join-Path $PSScriptRoot "_common.ps1")
Update-SessionPath

if (-not (Test-Path (Join-Path $BackDir ".env"))) {
    throw "back\.env manquant : lance d'abord .\scripts\install.ps1 puis .\scripts\restore-private.ps1."
}

Stop-Popote
New-Item -ItemType Directory -Force $LogDir | Out-Null
$stamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
Add-Content (Join-Path $LogDir "popote.log") "$stamp démarrage (ExposeApi=$ExposeApi)"

if (-not $NoBuild) {
    Build-Front *>> (Join-Path $LogDir "build.log")
}

$apiHost = if ($ExposeApi) { "0.0.0.0" } else { "127.0.0.1" }
if ($ExposeApi) { $env:MCP_ALLOWED_HOSTS = Get-McpAllowedHosts }

Start-Process -WindowStyle Hidden -WorkingDirectory $BackDir -FilePath "uv" `
    -ArgumentList "run", "uvicorn", "main:app", "--host", $apiHost, "--port", "$ApiPort" `
    -RedirectStandardOutput (Join-Path $LogDir "api.log") `
    -RedirectStandardError (Join-Path $LogDir "api.err.log")

$env:VITE_API_PROXY_TARGET = "http://127.0.0.1:$ApiPort"
Start-Process -WindowStyle Hidden -WorkingDirectory $FrontDir -FilePath "npm.cmd" `
    -ArgumentList "run", "preview", "--", "--port", "$FrontPort", "--strictPort" `
    -RedirectStandardOutput (Join-Path $LogDir "front.log") `
    -RedirectStandardError (Join-Path $LogDir "front.err.log")

$apiOk = Wait-Url "http://127.0.0.1:$ApiPort/health" 90
$frontOk = Wait-Url "http://127.0.0.1:$FrontPort/api/household" 60
$stamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
Add-Content (Join-Path $LogDir "popote.log") "$stamp api=$apiOk front=$frontOk"

if (-not ($apiOk -and $frontOk)) {
    Write-Host "Popote n'a pas démarré correctement (api=$apiOk, front=$frontOk). Voir le dossier logs\." -ForegroundColor Red
    exit 1
}
Write-Urls -ExposeApi:$ExposeApi
