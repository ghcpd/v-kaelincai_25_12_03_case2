import json
import sys
from datetime import datetime
from typing import Optional, Dict, Any


SENSITIVE_FIELDS = {"email", "phone", "ssn"}


def mask_sensitive(data: Dict[str, Any]) -> Dict[str, Any]:
    masked = {}
    for k, v in data.items():
        if k.lower() in SENSITIVE_FIELDS:
            masked[k] = "***"
        else:
            masked[k] = v
    return masked


def log_event(event: str, level: str = "INFO", **kwargs):
    payload = {
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "level": level,
        "event": event,
    }
    payload.update(mask_sensitive(kwargs))
    sys.stdout.write(json.dumps(payload) + "\n")
    sys.stdout.flush()
