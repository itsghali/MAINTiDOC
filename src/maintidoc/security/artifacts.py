"""A governed execution never persists raw diagnostic bodies by default."""
from contextlib import contextmanager
from contextvars import ContextVar
from pathlib import Path

PRIVATE=ContextVar('maintidoc_private_execution',default=False)

@contextmanager
def private_execution():
    token=PRIVATE.set(True)
    try:yield
    finally:PRIVATE.reset(token)

def write_text(path,value,**kwargs):
    if not PRIVATE.get():Path(path).write_text(value,**kwargs)

def write_bytes(path,value):
    if not PRIVATE.get():Path(path).write_bytes(value)
