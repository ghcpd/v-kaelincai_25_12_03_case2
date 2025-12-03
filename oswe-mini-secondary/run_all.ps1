# PowerShell runner for mac/windows
python tests/run_local.py
try {
    pytest ../issue_project/tests/test_regression.py -q
} catch {
    Write-Host "pytest not available — install pytest to run legacy tests"
}
