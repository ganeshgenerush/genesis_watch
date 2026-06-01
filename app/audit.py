from threading import Lock

from app.models import AuditEvent


class AuditLog:
    def __init__(self) -> None:
        self._events: list[AuditEvent] = []
        self._lock = Lock()

    def record(self, event: AuditEvent) -> AuditEvent:
        with self._lock:
            self._events.append(event)
        return event

    def list_events(self) -> list[AuditEvent]:
        with self._lock:
            return list(self._events)


audit_log = AuditLog()
