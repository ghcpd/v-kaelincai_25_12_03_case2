import requests
import pytest


@pytest.mark.timeout(5)
def test_provider_delayed_mode_timeout():
    # Hit the mock server delayed endpoint and assert we get a response within the timeout
    resp = requests.post('http://localhost:5003/v1/book', json={'mode':'delayed'}, timeout=4)
    assert resp.status_code == 200
    assert resp.json()['status'] == 'ok'
