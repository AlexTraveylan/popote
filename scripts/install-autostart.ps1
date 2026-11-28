param(
    [switch]$ExposeApi,
    [string]$BackupDir,
    [switch]$Remove
)

. (Join-Path $PSScriptRoot "_common.ps1")

$appTask = "Popote"
$backupTask = "Popote sauvegarde"

if ($Remove) {
    foreach ($name in @($appTask, $backupTask)) {
        if (Get-ScheduledTask -TaskName $name -ErrorAction SilentlyContinue) {
            Unregister-ScheduledTask -TaskName $name -Confirm:$false
            Write-Host "Tâche « $name » supprimée."
        }
    }
    return
}

$user = "$env:USERDOMAIN\$env:USERNAME"
$settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries `
    -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Hours 0) `
    -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 5)
$principal = New-ScheduledTaskPrincipal -UserId $user -LogonType Interactive -RunLevel Limited

$startScript = Join-Path $PSScriptRoot "start-background.ps1"
$startArgs = "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$startScript`""
if ($ExposeApi) { $startArgs += " -ExposeApi" }
$action = New-ScheduledTaskAction -Execute "powershell.exe" -Argument $startArgs -WorkingDirectory $Root
$trigger = New-ScheduledTaskTrigger -AtLogOn -User $user
$trigger.Delay = "PT30S"
Register-ScheduledTask -TaskName $appTask -Action $action -Trigger $trigger -Settings $settings `
    -Principal $principal -Description "Lance Popote (API + front) à l'ouverture de session." -Force | Out-Null
Write-Host "Tâche « $appTask » installée : Popote démarre à chaque ouverture de session de $user." -ForegroundColor Green

if ($BackupDir) {
    New-Item -ItemType Directory -Force $BackupDir | Out-Null
    $backupScript = Join-Path $PSScriptRoot "backup-private.ps1"
    $backupArgs = "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$backupScript`" -Destination `"$BackupDir`" -Keep 30"
    $backupAction = New-ScheduledTaskAction -Execute "powershell.exe" -Argument $backupArgs -WorkingDirectory $Root
    $daily = New-ScheduledTaskTrigger -Daily -At "03:00"
    Register-ScheduledTask -TaskName $backupTask -Action $backupAction -Trigger $daily -Settings $settings `
        -Principal $principal -Description "Sauvegarde quotidienne de la base et de la config Popote." -Force | Out-Null
    Write-Host "Tâche « $backupTask » installée : sauvegarde chaque nuit à 3 h dans $BackupDir (30 gardées)." -ForegroundColor Green
}

Write-Host ""
Write-Host "Pour que Popote reparte seul après une coupure de courant :"
Write-Host "  - ouverture de session automatique : touche Windows + R, « netplwiz » (voir docs\installation.md)"
Write-Host "  - pas de mise en veille : Paramètres > Système > Alimentation > Veille : Jamais"
Write-Host "Démarrer maintenant sans redémarrer : Start-ScheduledTask -TaskName Popote"
