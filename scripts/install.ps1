param(
    [switch]$SkipPrerequisites
)

. (Join-Path $PSScriptRoot "_common.ps1")

Write-Host "1/5 Outils (Git, uv, Node.js)..." -ForegroundColor Cyan
if (-not $SkipPrerequisites) {
    Assert-Command "winget" "Installe « App Installer » depuis le Microsoft Store, puis relance."
    $packages = @(
        @{ Command = "git"; Id = "Git.Git" },
        @{ Command = "uv"; Id = "astral-sh.uv" },
        @{ Command = "node"; Id = "OpenJS.NodeJS.LTS" }
    )
    foreach ($package in $packages) {
        Update-SessionPath
        if (Get-Command $package.Command -ErrorAction SilentlyContinue) {
            Write-Host "  $($package.Command) déjà installé"
            continue
        }
        Write-Host "  installation de $($package.Id)"
        winget install --id $package.Id --exact --silent --accept-package-agreements --accept-source-agreements
    }
}
Update-SessionPath
Assert-Command "uv" "Installe-le : winget install astral-sh.uv"
Assert-Command "npm.cmd" "Installe Node.js : winget install OpenJS.NodeJS.LTS"

Write-Host "2/5 Back-end : Python et dépendances (uv sync)..." -ForegroundColor Cyan
Push-Location $BackDir
try {
    uv sync
    if ($LASTEXITCODE) { throw "uv sync a échoué." }
}
finally {
    Pop-Location
}

Write-Host "3/5 Front : dépendances (npm ci)..." -ForegroundColor Cyan
Push-Location $FrontDir
try {
    npm.cmd ci
    if ($LASTEXITCODE) { throw "npm ci a échoué." }
}
finally {
    Pop-Location
}

Write-Host "4/5 Configuration du back-end (back\.env)..." -ForegroundColor Cyan
$envFile = Join-Path $BackDir ".env"
if (Test-Path $envFile) {
    Write-Host "  back\.env présent"
}
else {
    Copy-Item (Join-Path $BackDir ".env.example") $envFile
    Write-Host "  back\.env créé depuis .env.example : restaure tes données (scripts\restore-private.ps1)" -ForegroundColor Yellow
    Write-Host "  ou renseigne HOUSEHOLD_MEMBERS et OPENAI_API_KEY à la main." -ForegroundColor Yellow
}
New-Item -ItemType Directory -Force (Join-Path $BackDir "data") | Out-Null

Write-Host "5/5 Construction du front (npm run build)..." -ForegroundColor Cyan
Build-Front

Write-Host ""
Write-Host "Installation terminée." -ForegroundColor Green
Write-Host "  Lancer au premier plan     : .\scripts\start.ps1"
Write-Host "  Lancer en tâche de fond    : .\scripts\start-background.ps1"
Write-Host "  Démarrage automatique      : .\scripts\install-autostart.ps1"
Write-Host "  Pare-feu (en admin)        : .\scripts\open-firewall.ps1"
