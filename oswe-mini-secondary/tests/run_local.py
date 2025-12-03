"""Simple test runner (no pytest required) — runs the integration tests sequentially.
This script imports the test module and executes each test function, re-initializing the DB between tests.

Usage: python tests/run_local.py

It writes `results/results_post.json` summarizing pass/fail and collects basic metrics.
"""
import importlib
import sys
import os

# Ensure we can import local packages
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, ROOT)
import json
import time
import traceback
from src import store

MODULE = importlib.import_module('tests.test_integration')

TEST_FUNCS = [
    'test_healthy_path',
    'test_idempotency_key',
    'test_retry_with_backoff',
    'test_circuit_breaker_opens_after_threshold',
    'test_compensation_on_max_retries'
]

results = []

for name in TEST_FUNCS:
    # reset DB via the test module's fixture method to ensure module-level CONN is reset
    MODULE.clean_db()
    t0 = time.time()
    try:
        getattr(MODULE, name)()
        results.append({'name': name, 'result': 'PASS', 'duration_s': time.time() - t0})
    except Exception as e:
        tb = traceback.format_exc()
        results.append({'name': name, 'result': 'FAIL', 'duration_s': time.time() - t0, 'error': str(e), 'traceback': tb})

with open('results/results_post.json', 'w') as fh:
    json.dump({'results': results}, fh, indent=2)

print('Ran tests, summary:')
for r in results:
    print(f" - {r['name']}: {r['result']} ({r['duration_s']:.3f}s)")

# Write a simple aggregated metrics file
agg = {
    'total': len(results),
    'passed': sum(1 for r in results if r['result'] == 'PASS'),
    'failed': sum(1 for r in results if r['result'] != 'PASS')
}
with open('results/aggregated_metrics.json', 'w') as fh:
    json.dump(agg, fh, indent=2)

if agg['failed']:
    raise SystemExit('Some tests failed')
