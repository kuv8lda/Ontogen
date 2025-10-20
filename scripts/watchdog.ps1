$exe = Join-Path $PSScriptRoot '..\ontogen_env\Scripts\python.exe'
$script = Join-Path $PSScriptRoot '..\run_ontogen.py'
$recovery = Join-Path $PSScriptRoot '..\ontogen_recovery.py'
$maxCrashes = 3
# Crash observation window length
$crashWindowMinutes = 10
# Maintain an array of [DateTime] objects when crashes occurred
$crashTimes = @()

Write-Host "[watchdog] Monitoring $script (max $maxCrashes crashes in ${crashWindowMinutes}m triggers recovery)"

while ($true) {
  try {
    $proc = Start-Process -FilePath $exe -ArgumentList $script -PassThru -NoNewWindow -Wait
  } catch {
    Write-Warning "[watchdog] Failed to start process: $_"
  }
  $now = Get-Date
  $crashTimes += $now
  # Filter to keep only those within the last $crashWindowMinutes minutes
  $threshold = $now.AddMinutes(-$crashWindowMinutes)
  $crashTimes = $crashTimes | Where-Object { $_ -ge $threshold }
  if ($crashTimes.Count -ge $maxCrashes) {
    Write-Host "[watchdog] Multiple crashes ($($crashTimes.Count)) within window -> running recovery script"
    try { & $exe $recovery } catch { Write-Warning "[watchdog] Recovery script failed: $_" }
    $crashTimes = @()
  }
  Start-Sleep -Seconds 2
}
