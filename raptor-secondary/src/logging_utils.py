import json
import uuid
import datetime as dt
from typing import Any, Dict

SENSITIVE_FIELDS = {"phone", "phone_number", "email"}


def mask_sensitive(data: Dict[str, Any]) -> Dict[str, Any]:
    masked = {}
    for k, v in data.items():
        if k in SENSITIVE_FIELDS and isinstance(v, str):
            masked[k] = v[:3] + "***" if len(v) > 3 else "***"
        else:
            masked[k] = v
    return masked


def log_event(logger, message: str, **kwargs):
    enriched = {**kwargs}
    # mask sensitive fields in metadata if present
    if "metadata" in enriched and isinstance(enriched["metadata"], dict):
        enriched["metadata"] = mask_sensitive(enriched["metadata"])
    record = {
        "timestamp": dt.datetime.now(dt.timezone.utc).isoformat(),
        "message": message,
        **enriched,
    }
    logger(json.dumps(record))


class JsonFileLogger:
    def __init__(self, path: str):
        self.path = path

    def __call__(self, line: str):
        with open(self.path, "a", encoding="utf-8") as f:
            f.write(line + "\n")

    @staticmethod
    def new_request_id() -> str:
        return str(uuid.uuid4())
