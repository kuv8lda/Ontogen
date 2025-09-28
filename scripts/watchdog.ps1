$exe = Join-Path $PSScriptRoot '..\ontogen_env\Scripts\python.exe'
$script = Join-Path $PSScriptRoot '..\run_ontogen.py'
$recovery = Join-Path $PSScriptRoot '..\ontogen_recovery.py'
$maxCrashes = 3
$crashWindow = (New-TimeSpan -Minutes 10)
$crashTimes = @()

while ($true) {
  $proc = Start-Process -FilePath $exe -ArgumentList $script -PassThru -NoNewWindow -Wait
  $now = Get-Date
  $crashTimes += $now
  $crashTimes = $crashTimes | Where-Object { $now - $_ -le $crashWindow }
  if ($crashTimes.Count -ge $maxCrashes) {
    Write-Host "Multiple crashes detected; running recovery..."
    & $exe $recovery
    $crashTimes = @()
  }
  Start-Sleep -Seconds 2
}
