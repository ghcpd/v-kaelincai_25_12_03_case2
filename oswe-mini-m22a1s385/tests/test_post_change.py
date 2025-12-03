import json
import time
from src.app import handle_payload

with open('data/test_data.json') as f:
    cases = json.load(f)


def test_cases_run():
    results = []
    for c in cases:
        start = time.time()
        res = handle_payload(c['payload'])
        dur = (time.time() - start) * 1000
        expected = c.get('expected', {})
        results.append({'case_id': c['case_id'], 'res': res, 'dur_ms': dur, 'expected': expected})
        # basic asserts by expected code
        if expected.get('code') == 201:
            assert res['code'] in (200, 201)
        if expected.get('code') == 500:
            assert res['code'] == 500
    with open('results/results_post.json','w') as out:
        json.dump(results,out, indent=2)
    assert len(results) == len(cases)
