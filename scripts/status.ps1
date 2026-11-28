. (Join-Path $PSScriptRoot "_common.ps1")

$apiOk = Test-Url "http://127.0.0.1:$ApiPort/health"
$frontOk = Test-Url "http://127.0.0.1:$FrontPort/api/household"
$exposed = [bool](Get-NetTCPConnection -State Listen -LocalPort $ApiPort -ErrorAction SilentlyContinue |
        Where-Object { $_.LocalAddress -eq "0.0.0.0" })

Write-Host ("API   (port {0}) : {1}" -f $ApiPort, $(if ($apiOk) { "OK" } else { "arrêtée" }))
Write-Host ("Front (port {0}) : {1}" -f $FrontPort, $(if ($frontOk) { "OK" } else { "arrêté" }))
Write-Host ("API ouverte au réseau (MCP depuis un autre PC) : {0}" -f $(if ($exposed) { "oui" } else { "non" }))

foreach ($name in @("Popote", "Popote sauvegarde")) {
    $task = Get-ScheduledTask -TaskName $name -ErrorAction SilentlyContinue
    if ($task) {
        $info = Get-ScheduledTaskInfo -TaskName $name
        Write-Host ("Tâche « {0} » : {1}, dernier lancement {2}, résultat {3}" -f $name, $task.State, $info.LastRunTime, $info.LastTaskResult)
    }
    else {
        Write-Host "Tâche « $name » : non installée"
    }
}

if ($apiOk -and $frontOk) { Write-Urls -ExposeApi:$exposed }
