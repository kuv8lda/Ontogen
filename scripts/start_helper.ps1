# PowerShell script to archive logs, stop previous runners, spawn persistent runner, and probe health/ping/generate
$ts=(Get-Date).ToString('yyyyMMdd_HHmmss')
$dest="backups/logs_archive_$ts"
New-Item -ItemType Directory -Path $dest -Force | Out-Null
Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -and $_.CommandLine -match 'saiga_persistent_runner.py' } | ForEach-Object { Write-Output "Stopping process $($_.ProcessId)"; Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
Start-Sleep -Seconds 1
Get-ChildItem .\logs\*.log -File -ErrorAction SilentlyContinue | ForEach-Object { Move-Item -Path $_.FullName -Destination $dest -Force -ErrorAction SilentlyContinue }
Remove-Item -Path .\logs\saiga_persistent.ready -ErrorAction SilentlyContinue
$env:PERSISTENT_HELPER_PORT='5672'
Start-Process -FilePath python -ArgumentList '.\scripts\spawn_persistent_runner.py','--log','logs\spawn_test.log','--dry','--ready-file','logs/saiga_persistent.ready','--health-port','5673' -NoNewWindow -PassThru | Out-Null
Start-Sleep -Seconds 2
$env:PYTHONPATH=(Get-Location).Path
python .\scripts\_probe_health_ping_gen.py
