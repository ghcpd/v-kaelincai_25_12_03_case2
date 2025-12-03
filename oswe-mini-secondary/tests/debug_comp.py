import sys, os
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, ROOT)
from tests import test_integration as TI

# Reset DB as test fixture does
TI.clean_db()

try:
    TI.test_compensation_on_max_retries()
    print('TEST OK')
except AssertionError as e:
    print('Assertion failed:', e)
except Exception as ex:
    import traceback
    print('Exception:', traceback.format_exc())

# Inspect DB status: fetch outbox and appointments
from src import store
conn = TI.CONN
print('Appointments:')
print([r for r in conn.execute('SELECT * FROM appointments').fetchall()])
print('Outbox:')
print([r for r in conn.execute('SELECT * FROM outbox').fetchall()])
