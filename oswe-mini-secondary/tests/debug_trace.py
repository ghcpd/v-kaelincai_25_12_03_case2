import sys, os
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, ROOT)
from src import store, worker
from mocks.api_v2 import calendar_mock, notification_mock

CONN = store.init_db()
print('Creating appointment')
appt = store.create_appointment(CONN, 'debug-user','2025-12-14T09:00:00Z','2025-12-14T09:30:00Z')
print('APPT ->', appt)
print('Outbox rows initial:')
print(store.fetch_pending_outbox(CONN))

cal_client = calendar_mock.make_client(timeout=True)
notif_client = notification_mock.make_client(fail=False)
clients = {'calendar': cal_client, 'notification': notif_client}

print('\nFirst run')
res1 = worker.process_outbox(CONN, clients, max_attempts=2)
print('res1', res1)
print('Outbox after run1:', store.fetch_pending_outbox(CONN))
print('Appointment after run1:', store.get_appointment(CONN, appt['appointment_id']))

print('\nSecond run')
res2 = worker.process_outbox(CONN, clients, max_attempts=2)
print('res2', res2)
print('Outbox after run2:', store.fetch_pending_outbox(CONN))
print('Appointment after run2:', store.get_appointment(CONN, appt['appointment_id']))

print('\nDone')
