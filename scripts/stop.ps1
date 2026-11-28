. (Join-Path $PSScriptRoot "_common.ps1")

Stop-Popote
if (Get-PortOwners @($ApiPort, $FrontPort)) {
    Write-Host "Un processus occupe encore le port $ApiPort ou $FrontPort." -ForegroundColor Yellow
    exit 1
}
Write-Host "Popote est arrêté."
