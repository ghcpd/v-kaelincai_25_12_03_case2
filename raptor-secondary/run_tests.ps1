param(
  [string]$PythonCmd = "C:/Users/v-kaelincai/AppData/Local/Programs/Python/Python314/python.exe"
)
$ErrorActionPreference = "Stop"
$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $scriptDir

if (-not (Test-Path "results")) { New-Item -ItemType Directory -Path "results" | Out-Null }
if (-not (Test-Path "logs")) { New-Item -ItemType Directory -Path "logs" | Out-Null }

& $PythonCmd -m pytest tests --maxfail=1 --json-report --json-report-file results/results_post.json 2>&1 | Tee-Object -FilePath logs/log_post.txt

if (Test-Path "results/results_post.json") {
  $data = Get-Content "results/results_post.json" | ConvertFrom-Json
  $summary = [ordered]@{
    total = $data.summary.total
    passed = $data.summary.passed
    failed = $data.summary.failed
    skipped = $data.summary.skipped
    duration = $data.summary.duration
  }
  $summary | ConvertTo-Json -Depth 3 | Out-File "results/results_post_summary.json"
}
