"""Small in-process TTL + LRU cache.

Contract
--------
* An entry is valid while ``now - stored_at < ttl``. At exactly ``ttl`` it is expired.
* Both ``get`` and ``set`` make the key the most recently used one.
* ``set`` on an existing key replaces the value and restarts its TTL.
* When the cache is full, expired entries are dropped before any live entry is evicted.
  Only if no entry has expired is the least recently used live entry evicted.
* ``len(cache)`` counts live entries only.
* ``None`` is a legal value and must be cached like any other.
* ``get_or_compute`` never caches a failure: if the factory raises, nothing is stored.
"""
from collections import OrderedDict
import time

_MISSING = object()


class TTLCache:
    def __init__(self, maxsize, ttl, clock=time.monotonic):
        if maxsize <= 0:
            raise ValueError("maxsize must be positive")
        self.maxsize = maxsize
        self.ttl = ttl
        self._clock = clock
        self._data = OrderedDict()

    def _expired(self, stored_at):
        return self._clock() - stored_at >= self.ttl

    def _purge(self):
        for key in [k for k, (_, at) in self._data.items() if self._expired(at)]:
            del self._data[key]

    def get(self, key, default=None):
        entry = self._data.get(key)
        if entry is None:
            return default
        value, stored_at = entry
        if self._expired(stored_at):
            del self._data[key]
            return default
        self._data.move_to_end(key)
        return value

    def set(self, key, value):
        if key not in self._data and len(self._data) >= self.maxsize:
            self._purge()
            if len(self._data) >= self.maxsize:
                self._data.popitem(last=False)
        self._data[key] = (value, self._clock())
        self._data.move_to_end(key)

    def get_or_compute(self, key, factory):
        value = self.get(key, _MISSING)
        if value is _MISSING:
            value = factory()
            self.set(key, value)
        return value

    def __len__(self):
        self._purge()
        return len(self._data)

    def __contains__(self, key):
        entry = self._data.get(key)
        return entry is not None and not self._expired(entry[1])
