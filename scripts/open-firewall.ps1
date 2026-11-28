param(
    [switch]$ExposeApi
)

. (Join-Path $PSScriptRoot "_common.ps1")

$identity = [Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()
if (-not $identity.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    throw "Lance ce script dans un PowerShell ouvert en administrateur (clic droit > Exécuter en tant qu'administrateur)."
}

$rules = @(@{ Name = "Popote front"; Port = $FrontPort })
if ($ExposeApi) { $rules += @{ Name = "Popote API et MCP"; Port = $ApiPort } }

foreach ($rule in $rules) {
    Get-NetFirewallRule -DisplayName $rule.Name -ErrorAction SilentlyContinue | Remove-NetFirewallRule
    New-NetFirewallRule -DisplayName $rule.Name -Direction Inbound -Action Allow -Protocol TCP `
        -LocalPort $rule.Port -RemoteAddress LocalSubnet -Profile Any | Out-Null
    Write-Host "Pare-feu : port $($rule.Port) ouvert au réseau local (« $($rule.Name) »)." -ForegroundColor Green
}
