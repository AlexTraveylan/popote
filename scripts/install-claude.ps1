param(
    [string]$Server = "localhost",
    [switch]$SkillsOnly
)

. (Join-Path $PSScriptRoot "_common.ps1")

function Find-ClaudeCli {
    $command = Get-Command claude -ErrorAction SilentlyContinue
    if ($command) { return $command.Source }
    $candidates = @(
        (Join-Path $env:USERPROFILE ".local\bin\claude.exe"),
        (Join-Path $env:APPDATA "npm\claude.cmd")
    )
    $candidates += Get-ChildItem (Join-Path $env:LOCALAPPDATA "Claude-Data") -Recurse -Filter "claude.exe" -ErrorAction SilentlyContinue |
        Sort-Object LastWriteTime -Descending |
        Select-Object -ExpandProperty FullName
    return $candidates | Where-Object { $_ -and (Test-Path $_) } | Select-Object -First 1
}

$source = Join-Path $Root ".claude\skills"
$target = Join-Path $HOME ".claude\skills"
New-Item -ItemType Directory -Force $target | Out-Null
foreach ($skill in Get-ChildItem $source -Directory -Filter "popote-*") {
    $destination = Join-Path $target $skill.Name
    if (Test-Path $destination) { Remove-Item $destination -Recurse -Force }
    Copy-Item $skill.FullName $destination -Recurse
    Write-Host "Skill installé : $($skill.Name)"
}
Write-Host "Les skills Popote sont disponibles dans Claude Code depuis n'importe quel dossier ($target)." -ForegroundColor Green

if ($SkillsOnly) { return }

$url = "http://${Server}:$ApiPort/mcp"
$claude = Find-ClaudeCli
if (-not $claude) {
    Write-Host ""
    Write-Host "Claude Code (commande « claude ») introuvable. Une fois installé, brancher le MCP avec :" -ForegroundColor Yellow
    Write-Host "  claude mcp add --transport http --scope user popote $url"
    return
}

try { & $claude mcp remove popote --scope user 2>$null | Out-Null } catch { Write-Verbose "Pas de MCP popote à retirer." }
& $claude mcp add --transport http --scope user popote $url
if ($LASTEXITCODE) { throw "L'ajout du serveur MCP a échoué." }
Write-Host "Serveur MCP « popote » branché sur $url pour toutes les sessions Claude Code." -ForegroundColor Green
if (-not (Test-Url "http://${Server}:$ApiPort/health")) {
    Write-Host "Attention : Popote ne répond pas sur http://${Server}:$ApiPort (arrêté, ou lancé sans -ExposeApi)." -ForegroundColor Yellow
}
Write-Host "Vérifier : claude mcp list  (popote doit être « Connected »). Les sessions déjà ouvertes doivent être relancées."
