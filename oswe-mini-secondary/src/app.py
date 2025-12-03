from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, Field, validator
from typing import Optional
from .store import get_conn, init_db, create_appointment, get_appointment, set_appointment_status, add_outbox
import uuid

app = FastAPI(title="Appointment Service v2 (demo)")

# Database initialization — created once per test/process
CONN = init_db()


class AppointmentCreate(BaseModel):
    user_id: str = Field(...)
    start_time: str = Field(...)
    end_time: str = Field(...)
    metadata: Optional[dict] = {}

    @validator('start_time', 'end_time')
    def must_be_iso(cls, v):
        # rudimentary check
        if 'T' not in v:
            raise ValueError('must be ISO-8601 timestamp')
        return v


@app.post('/appointments')
async def create(payload: AppointmentCreate, idempotency_key: Optional[str] = Header(None)):
    # Validate times: start < end (string compare is ok for simple cases, test-driven)
    if payload.start_time >= payload.end_time:
        raise HTTPException(status_code=422, detail='start_time must be before end_time')

    # Create appointment (persist + write outbox)
    appt = create_appointment(CONN, payload.user_id, payload.start_time, payload.end_time, idempotency_key=idempotency_key, metadata=payload.metadata)

    return {
        'appointment_id': appt['appointment_id'],
        'status': appt['status']
    }


@app.get('/appointments/{appointment_id}')
async def read_appointment(appointment_id: str):
    appt = get_appointment(CONN, appointment_id)
    if not appt:
        raise HTTPException(status_code=404, detail='appointment not found')
    return appt


class AppointmentPatch(BaseModel):
    status: str


@app.patch('/appointments/{appointment_id}')
async def patch_appointment(appointment_id: str, payload: AppointmentPatch):
    appt = get_appointment(CONN, appointment_id)
    if not appt:
        raise HTTPException(status_code=404, detail='appointment not found')

    # For demo: allow setting CANCELLED or CONFIRMED
    if payload.status not in ('CANCELLED', 'CONFIRMED'):
        raise HTTPException(status_code=400, detail='unsupported status')

    set_appointment_status(CONN, appointment_id, payload.status)

    # write event to outbox (e.g., notify)
    add_outbox(CONN, appointment_id, f'APPOINTMENT.STATUS_CHANGED.v1', {'status': payload.status})

    return {'appointment_id': appointment_id, 'status': payload.status}


# Simple health
@app.get('/health')
async def health():
    return {'status': 'ok'}
