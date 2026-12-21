"""Single-process repository. No lock held across inference except the session's own."""
import asyncio
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from time import monotonic
from uuid import UUID, uuid4

from .state import Session


class SessionUnavailable(Exception):
    pass


@dataclass
class Entry:
    owner: str = field(repr=False)
    state: Session
    touched: float
    lock: asyncio.Lock = field(default_factory=asyncio.Lock)


class Sessions:
    def __init__(self, maximum=256, timeout=1800, clock=monotonic):
        self.maximum, self.timeout, self.clock = maximum, timeout, clock
        self.entries: dict[UUID, Entry] = {}
        self.revoked: dict[UUID, float] = {}

    def _remove(self, sid):
        self.entries.pop(sid, None)
        self.revoked[sid] = self.clock()
        if len(self.revoked) > self.maximum * 2:
            del self.revoked[next(iter(self.revoked))]

    def expire(self):
        now = self.clock()
        for sid, item in list(self.entries.items()):
            if not item.lock.locked() and now - item.touched >= self.timeout:
                self._remove(sid)

    def reset(self, owner, sid=None):
        for key, item in list(self.entries.items()):
            if item.owner == owner and (sid is None or sid == key):
                self._remove(key)

    @asynccontextmanager
    async def transaction(self, owner: str, sid: UUID | None):
        self.expire()
        sid = sid or uuid4()
        item = self.entries.get(sid)
        if not owner or sid in self.revoked or (item and item.owner != owner):
            raise SessionUnavailable
        if not item:
            if len(self.entries) >= self.maximum:
                idle = [key for key, e in self.entries.items() if not e.lock.locked()]
                if not idle:
                    raise SessionUnavailable
                self._remove(min(idle, key=lambda key: self.entries[key].touched))
            item = self.entries[sid] = Entry(owner, Session(session_id=sid), self.clock())
        async with item.lock:
            if self.entries.get(sid) is not item:
                raise SessionUnavailable
            yield item
            if self.entries.get(sid) is not item:
                raise SessionUnavailable
            item.touched = self.clock()
