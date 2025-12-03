"""Calendar mock client used by tests.

The client exposes `make_client()` which returns a callable that will accept an outbox row
and return (success_bool, response). The client can be configured to fail N times before success
or to raise a timeout exception.
"""

from typing import Dict, Any, Tuple
import time


class CalendarMock:
    def __init__(self, fail_first_n=0, timeout=False):
        self.fail_first_n = fail_first_n
        self.calls = 0
        self.timeout = timeout

    def __call__(self, outbox_row: Dict[str, Any]) -> Tuple[bool, Any]:
        self.calls += 1
        if self.timeout:
            # Simulate a timeout/raise
            raise TimeoutError('calendar client timeout')

        if self.calls <= self.fail_first_n:
            return False, {'error': 'simulated failure'}

        # On success, return success payload
        time.sleep(0)  # placeholder for processing
        return True, {'result': 'scheduled', 'appointment_id': outbox_row['appointment_id']}


def make_client(fail_first_n=0, timeout=False):
    return CalendarMock(fail_first_n=fail_first_n, timeout=timeout)
