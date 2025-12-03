"""
Simple v2 runtime showing appointment handling logic for greenfield design.
This is intentionally minimal: shows idempotency, retries, and logging hooks.
"""
import uuid
import time

class AppointmentServiceV2:
    def __init__(self):
        self.store = {}

    def process_request(self, request):
        # idempotency: use idempotency_key from request if present
        key = request.get('idempotency_key') or str(uuid.uuid4())
        if key in self.store:
            return {'status':'ok','code':200,'message':'duplicate','idempotency_key':key}
        # support test modes to emulate provider behavior
        mode = request.get('mode')
        if mode == 'error':
            # simulate provider error
            self.store[key] = {'request': request, 'status':'BOOKING_FAILED'}
            return {'status':'error','code':500,'message':'provider_error','idempotency_key':key}
        if mode == 'delayed':
            # simulate slow provider response
            time.sleep(2)
        else:
            # normal small processing delay
            time.sleep(0.01)

        self.store[key] = {'request': request, 'status':'processed'}
        return {'status':'ok','code':201,'idempotency_key':key}

service = AppointmentServiceV2()

def handle_payload(payload):
    return service.process_request(payload)
