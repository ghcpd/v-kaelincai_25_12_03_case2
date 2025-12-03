param(
  [string]$PythonCmd = "C:/Users/v-kaelincai/AppData/Local/Programs/Python/Python314/python.exe"
)
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$legacyDir = Join-Path $root "..\issue_project"
$newDir = Join-Path $root "..\raptor-secondary"
$resultsDir = Join-Path $root "results"
$logsDir = Join-Path $root "logs"
if (-not (Test-Path $resultsDir)) { New-Item -ItemType Directory -Path $resultsDir | Out-Null }
if (-not (Test-Path $logsDir)) { New-Item -ItemType Directory -Path $logsDir | Out-Null }

# Legacy tests
Push-Location $legacyDir
try {
  & $PythonCmd -m pytest tests/test_regression.py --json-report --json-report-file (Join-Path $resultsDir "results_pre.json") 2>&1 | Tee-Object -FilePath (Join-Path $logsDir "legacy_tests.log")
} catch {
  Write-Host "Legacy tests encountered failures (expected for regression)."
}
Pop-Location

# New system tests
Push-Location $newDir
try {
  ./run_tests.ps1 -PythonCmd $PythonCmd
} catch {
  Write-Host "New system tests encountered failures."
}
Pop-Location

# Copy post results
$postSrc = Join-Path $newDir "results/results_post.json"
$postDst = Join-Path $resultsDir "results_post.json"
if (Test-Path $postSrc) { Copy-Item $postSrc $postDst -Force }

# Aggregated metrics
$prePath = Join-Path $resultsDir "results_pre.json"
$postPath = Join-Path $resultsDir "results_post.json"
$aggPath = Join-Path $resultsDir "aggregated_metrics.json"
$preData = @{}
$postData = @{}
if (Test-Path $prePath) { $preData = (Get-Content $prePath | ConvertFrom-Json).summary }
if (Test-Path $postPath) { $postData = (Get-Content $postPath | ConvertFrom-Json).summary }
$metrics = [ordered]@{
  legacy = $preData
  new = $postData
  delta_passed = ($postData.passed -as [int]) - ($preData.passed -as [int])
  delta_failed = ($postData.failed -as [int]) - ($preData.failed -as [int])
}
$metrics | ConvertTo-Json -Depth 5 | Out-File $aggPath
