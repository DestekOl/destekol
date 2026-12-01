# Oturum acilinca yayini kendiliginden baslatir (Windows Gorev Zamanlayici). Kaldirmak icin: -Remove
param([switch]$Remove)
$name = "Destekol yayin"
if ($Remove) { Unregister-ScheduledTask -TaskName $name -Confirm:$false; return }
$action = New-ScheduledTaskAction -Execute "powershell.exe" -Argument "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$PSScriptRoot\start.ps1`""
$trigger = New-ScheduledTaskTrigger -AtLogOn -User $env:USERNAME
$settings = New-ScheduledTaskSettingsSet -RestartCount 5 -RestartInterval (New-TimeSpan -Minutes 1) -ExecutionTimeLimit 0 -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
Register-ScheduledTask -TaskName $name -Action $action -Trigger $trigger -Settings $settings
