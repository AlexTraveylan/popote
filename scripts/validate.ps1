. (Join-Path $PSScriptRoot "_common.ps1")
Update-SessionPath

Write-Host "== Back ==" -ForegroundColor Cyan
& (Join-Path $BackDir "scripts\validate.ps1")
if ($LASTEXITCODE) { exit $LASTEXITCODE }

Write-Host "== Front ==" -ForegroundColor Cyan
Push-Location $FrontDir
try {
    npm.cmd run validate
    if ($LASTEXITCODE) { exit $LASTEXITCODE }
    npm.cmd run build
    if ($LASTEXITCODE) { exit $LASTEXITCODE }
}
finally {
    Pop-Location
}

Write-Host "Back et front sont verts." -ForegroundColor Green
