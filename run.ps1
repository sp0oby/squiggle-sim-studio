# What If Studio launcher: sets up Python the first time, loads your key from .env, runs things.
#
#   .\run.ps1 studio      -> open the Studio at http://127.0.0.1:8790   (same as double-clicking "What If Studio.bat")
#   .\run.ps1 daily       -> make today's video now (what the daily schedule runs)
#   .\run.ps1 schedule    -> install the Windows daily schedule at the time in brand\settings.json
#   .\run.ps1 unschedule  -> remove it
#   .\run.ps1 demo        -> a free simulated team run in this window

param([string]$target = "studio")
Set-Location $PSScriptRoot

# Make (or repair) the desktop shortcut with Kevin's icon. Windows builds it, so it always works.
try {
  $lnk = Join-Path ([Environment]::GetFolderPath("Desktop")) "Squiggle Sim Studio.lnk"
  $sc = (New-Object -ComObject WScript.Shell).CreateShortcut($lnk)
  $sc.TargetPath = Join-Path $PSScriptRoot "What If Studio.bat"
  $sc.WorkingDirectory = $PSScriptRoot
  $sc.IconLocation = (Join-Path $PSScriptRoot "brand\art\squigglesim.ico") + ",0"
  $sc.Description = "Open the Squiggle Sim studio"
  $sc.WindowStyle = 1
  $sc.Save()
} catch {}

# Already running? Then the shortcut just opens the dashboard.
if ($target -eq "studio") {
  try { Invoke-WebRequest "http://127.0.0.1:8790/api/settings" -UseBasicParsing -TimeoutSec 2 | Out-Null; Start-Process "http://127.0.0.1:8790"; exit 0 } catch {}
}
$py = ".\.venv\Scripts\python.exe"
$task = "WhatIfStudio Daily"

if (-not (Test-Path $py)) {
  Write-Host "First run: setting up Python for the Studio (one time, a few minutes)..." -ForegroundColor Cyan
  $base = $null
  if (Get-Command py -ErrorAction SilentlyContinue) { $base = "py"; $baseArgs = @("-3", "-m", "venv", ".venv") }
  elseif (Get-Command python -ErrorAction SilentlyContinue) { $base = "python"; $baseArgs = @("-m", "venv", ".venv") }
  if (-not $base) { Write-Host "Python isn't installed. Get it from python.org (3.11 or newer), then run this again." -ForegroundColor Yellow; exit 1 }
  & $base @baseArgs
  & $py -m pip install --upgrade pip --quiet
  & $py -m pip install -r requirements.txt --quiet
  if ($LASTEXITCODE -ne 0) { Write-Host "Package install failed. Check your internet connection and run again." -ForegroundColor Yellow; exit 1 }
}
if (-not (Test-Path ".models\kokoro-v1.0.onnx")) {
  Write-Host "Downloading the free voice model (one time, about 350 MB)..." -ForegroundColor Cyan
  & $py tools\setup_models.py
}

if (Test-Path ".env") {
  Get-Content ".env" | Where-Object { $_ -match '^\s*[^#].*=' } | ForEach-Object {
    $name, $value = $_ -split '=', 2
    [Environment]::SetEnvironmentVariable($name.Trim(), $value.Trim().Trim('"'), "Process")
  }
}
if (-not $env:ANTHROPIC_API_KEY -or $env:ANTHROPIC_API_KEY -like "*xxxx*") {
  Write-Host "No Anthropic key in .env yet: the Studio opens and the free demo works, but real runs need it." -ForegroundColor Yellow
  Write-Host "  copy .env.example .env   then paste your key into .env" -ForegroundColor Yellow
}

switch ($target) {
  "studio" { Start-Process powershell -WindowStyle Hidden -ArgumentList '-NoProfile -Command "Start-Sleep 2; Start-Process http://127.0.0.1:8790"'
             & $py studio_server.py }
  "serve"  { & $py studio_server.py }
  "daily"  { & $py studio_team.py daily --scheduled }
  "demo"   { & $py studio_team.py demo }
  "schedule" {
    $time = "09:00"
    if (Test-Path "brand\settings.json") { $s = Get-Content "brand\settings.json" -Raw | ConvertFrom-Json; if ($s.daily_time) { $time = $s.daily_time } }
    $action = New-ScheduledTaskAction -Execute "powershell.exe" -Argument "-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File `"$PSScriptRoot\run.ps1`" daily" -WorkingDirectory $PSScriptRoot
    $trigger = New-ScheduledTaskTrigger -Daily -At $time
    $opts = New-ScheduledTaskSettingsSet -WakeToRun -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit (New-TimeSpan -Hours 2)
    Register-ScheduledTask -TaskName $task -Action $action -Trigger $trigger -Settings $opts -Description "What If Studio: make today's video" -Force | Out-Null
    Write-Host "Daily run installed at $time." -ForegroundColor Green
  }
  "unschedule" { Unregister-ScheduledTask -TaskName $task -Confirm:$false -ErrorAction SilentlyContinue; Write-Host "Daily run removed." }
  default  { Write-Host "Unknown option '$target'. Use: studio | daily | schedule | unschedule | demo" -ForegroundColor Yellow }
}
