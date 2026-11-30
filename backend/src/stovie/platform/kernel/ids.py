"""Clock and IdGenerator ports with system implementations. UUIDv7 is written here (no uuid7 in 3.13)."""

from __future__ import annotations

import os
import threading
import time
from datetime import UTC, datetime
from typing import Protocol
from uuid import UUID


class Clock(Protocol):
    def now(self) -> datetime: ...  # timezone-aware, UTC


class IdGenerator(Protocol):
    def new_id(self) -> UUID: ...


class SystemClock:
    def now(self) -> datetime:
        return datetime.now(UTC)


_RAND_BITS = 74  # rand_a (12) + rand_b (62)
_lock = threading.Lock()
_last_ms = 0
_last_rand = 0


def uuid7() -> UUID:
    """RFC 9562 UUIDv7: 48 bit unix ms, version 7, random bits. Monotonic within the process."""
    global _last_ms, _last_rand
    with _lock:
        ms = time.time_ns() // 1_000_000
        if ms > _last_ms:
            _last_ms = ms
            _last_rand = int.from_bytes(os.urandom(10)) >> 7  # 73 bits: headroom for increments
        else:  # same ms or clock went back: keep order by counting up
            _last_rand += 1
            if _last_rand >> _RAND_BITS:
                _last_ms, _last_rand = _last_ms + 1, 0
        ms, rand = _last_ms, _last_rand
    rand_a, rand_b = rand >> 62, rand & ((1 << 62) - 1)
    return UUID(int=(ms << 80) | (0x7 << 76) | (rand_a << 64) | (0b10 << 62) | rand_b)


class Uuid7Generator:
    def new_id(self) -> UUID:
        return uuid7()
