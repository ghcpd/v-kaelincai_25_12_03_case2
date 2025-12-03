# Test runner script for MNIST Inference Service v2

Write-Host "=====================================" -ForegroundColor Cyan
Write-Host " MNIST Inference Service v2.0 Tests" -ForegroundColor Cyan
Write-Host "=====================================" -ForegroundColor Cyan
Write-Host ""

# Check Python installation
Write-Host "[1/5] Checking Python installation..." -ForegroundColor Yellow
python --version
if ($LASTEXITCODE -ne 0) {
    Write-Host "Error: Python not found. Please install Python 3.8+" -ForegroundColor Red
    exit 1
}
Write-Host "✓ Python installed" -ForegroundColor Green
Write-Host ""

# Install dependencies
Write-Host "[2/5] Installing dependencies..." -ForegroundColor Yellow
pip install -r requirements.txt --quiet
if ($LASTEXITCODE -ne 0) {
    Write-Host "Error: Failed to install dependencies" -ForegroundColor Red
    exit 1
}
Write-Host "✓ Dependencies installed" -ForegroundColor Green
Write-Host ""

# Generate test data
Write-Host "[3/5] Generating test data..." -ForegroundColor Yellow
python generate_test_data.py
if ($LASTEXITCODE -ne 0) {
    Write-Host "Error: Failed to generate test data" -ForegroundColor Red
    exit 1
}
Write-Host "✓ Test data generated" -ForegroundColor Green
Write-Host ""

# Run tests
Write-Host "[4/5] Running test suite..." -ForegroundColor Yellow
Write-Host ""
pytest tests/ -v --tb=short
$testResult = $LASTEXITCODE
Write-Host ""

# Generate results
Write-Host "[5/5] Generating test results..." -ForegroundColor Yellow

$resultsDir = "results"
if (-not (Test-Path $resultsDir)) {
    New-Item -ItemType Directory -Path $resultsDir | Out-Null
}

$timestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
$results = @{
    timestamp = $timestamp
    version = "2.0.0"
    tests_passed = ($testResult -eq 0)
    test_exit_code = $testResult
}

$results | ConvertTo-Json | Set-Content "$resultsDir/results_v2.json"
Write-Host "✓ Results saved to results/results_v2.json" -ForegroundColor Green
Write-Host ""

# Summary
Write-Host "=====================================" -ForegroundColor Cyan
Write-Host " Test Summary" -ForegroundColor Cyan
Write-Host "=====================================" -ForegroundColor Cyan

if ($testResult -eq 0) {
    Write-Host "✅ All tests PASSED" -ForegroundColor Green
    Write-Host ""
    Write-Host "Next steps:" -ForegroundColor Cyan
    Write-Host "  1. Review test results in results/results_v2.json"
    Write-Host "  2. Check logs in logs/ directory (if generated)"
    Write-Host "  3. See ANALYSIS.md for architecture details"
    Write-Host "  4. See compare_report.md for legacy comparison"
} else {
    Write-Host "❌ Some tests FAILED" -ForegroundColor Red
    Write-Host ""
    Write-Host "Troubleshooting:" -ForegroundColor Yellow
    Write-Host "  - Check test output above for details"
    Write-Host "  - Ensure test data was generated correctly"
    Write-Host "  - Run 'pytest tests/ -v --tb=long' for more details"
    exit 1
}

Write-Host ""
Write-Host "For detailed analysis, see:" -ForegroundColor Cyan
Write-Host "  - ANALYSIS.md: Architecture & design decisions"
Write-Host "  - README.md: Usage guide & API documentation"
Write-Host "  - compare_report.md: Legacy vs. v2.0 comparison"
Write-Host ""
