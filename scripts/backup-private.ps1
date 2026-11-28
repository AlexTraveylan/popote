param(
    [Parameter(Mandatory = $true)]
    [string]$Destination,
    [int]$Keep = 0
)

. (Join-Path $PSScriptRoot "_common.ps1")
Update-SessionPath

$dataDir = Join-Path $BackDir "data"
$database = Join-Path $dataDir "popote.db"
$target = Join-Path $Destination ("popote-private-" + (Get-Date -Format "yyyy-MM-dd_HHmm"))
New-Item -ItemType Directory -Force $target | Out-Null

$envFile = Join-Path $BackDir ".env"
if (Test-Path $envFile) { Copy-Item $envFile (Join-Path $target "back.env") }

$seed = Join-Path $dataDir "private_seed.json"
if (Test-Path $seed) { Copy-Item $seed (Join-Path $target "private_seed.json") }

if (Test-Path $database) {
    $copy = Join-Path $target "popote.db"
    $code = "import sqlite3, sys; src = sqlite3.connect(sys.argv[1]); dst = sqlite3.connect(sys.argv[2]); src.backup(dst); dst.close(); src.close()"
    uv run --project $BackDir python -c $code $database $copy
    if ($LASTEXITCODE) { throw "La copie de la base a échoué." }
}

$readme = @"
Sauvegarde Popote du $(Get-Date -Format "dd/MM/yyyy HH:mm") (PC $env:COMPUTERNAME)

back.env            -> back\.env           (membres du foyer, clé OpenAI, modèle)
popote.db           -> back\data\popote.db (recettes, stock, goûts, repas cuisinés, courses)
private_seed.json   -> back\data\private_seed.json (seed privé, utilisé seulement si la base est vide)

Restauration : .\scripts\restore-private.ps1 -Source "<ce dossier>"
Ne jamais mettre ces fichiers sur GitHub : ils contiennent la clé OpenAI et les données du foyer.
"@
Set-Content -Path (Join-Path $target "LISEZ-MOI.txt") -Value $readme -Encoding UTF8

if ($Keep -gt 0) {
    Get-ChildItem $Destination -Directory -Filter "popote-private-*" |
        Sort-Object Name -Descending |
        Select-Object -Skip $Keep |
        Remove-Item -Recurse -Force
}

Write-Host "Sauvegarde écrite dans $target" -ForegroundColor Green
