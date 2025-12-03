"""Notification mock used by tests. Always succeeds unless configured otherwise."""
from typing import Dict, Any, Tuple


class NotificationMock:
    def __init__(self, fail=False):
        self.fail = fail
        self.calls = 0

    def __call__(self, outbox_row: Dict[str, Any]) -> Tuple[bool, Any]:
        self.calls += 1
        if self.fail:
            return False, {'error': 'notification failed'}
        return True, {'result': 'notified', 'appointment_id': outbox_row['appointment_id']}


def make_client(fail=False):
    return NotificationMock(fail=fail)
