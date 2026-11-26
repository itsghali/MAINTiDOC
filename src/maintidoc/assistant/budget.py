"""Per-request budget shared by graph and nested model service calls."""
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, field
from threading import Lock

from maintidoc.ingestion.model import IngestionError


@dataclass
class Budget:
    model: int = 0
    mcp: int = 0
    events: list = field(default_factory=list)
    on_charge: object = field(default=None, repr=False)
    _lock: Lock = field(default_factory=Lock, repr=False)

    def charge(self, kind, label, count=1):
        if kind not in {'model', 'mcp'} or type(count) is not int or count < 1:
            raise IngestionError('INVALID_REQUEST')
        with self._lock:
            limit = 6 if kind == 'model' else 3
            if getattr(self, kind) + count > limit:
                raise IngestionError('RESOURCE_LIMIT')
            if self.on_charge is not None:
                self.on_charge(self.model, self.mcp, kind, label, count)
            setattr(self, kind, getattr(self, kind) + count)
            self.events.append(dict(kind=kind, operation=label, count=count))


ACTIVE = ContextVar('maintidoc_request_budget', default=None)


def charge(kind, label, count=1):
    budget = ACTIVE.get()
    if budget is not None:
        budget.charge(kind, label, count)


@contextmanager
def scope(budget):
    # Nested operations cannot reset the parent allowance.
    active = ACTIVE.get()
    if active is not None and active is not budget:
        raise IngestionError('RESOURCE_LIMIT')
    token = ACTIVE.set(budget)
    try:
        yield budget
    finally:
        ACTIVE.reset(token)
