"""Un calcul en cours cède la place au suivant sans attendre son délai."""
from __future__ import annotations

import threading
import time

_local = threading.local()


def bind(holder, epoch):
    _local.holder = holder
    _local.epoch = epoch


def armed():
    holder = getattr(_local, "holder", None)
    return holder is not None and getattr(_local, "epoch", None) is not None


def replaced():
    holder = getattr(_local, "holder", None)
    epoch = getattr(_local, "epoch", None)
    if holder is None or epoch is None:
        return False
    return holder.get("epoch") != epoch


def poll_wait(event, timeout, watch):
    """`ready`, `timeout` ou `replaced`. Le délai entier n'est pas attendu si le calcul est remplacé."""
    deadline = time.monotonic() + float(timeout)
    while True:
        if watch and replaced():
            return "replaced"
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            return "timeout"
        step = min(0.05, remaining) if watch else remaining
        if event.wait(step):
            return "ready"
