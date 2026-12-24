"""Set of half-open integer intervals [start, end), kept sorted, disjoint and merged."""
from bisect import bisect_right


class IntervalSet:
    def __init__(self, pairs=()):
        self._items = []
        for start, end in pairs:
            self.add(start, end)

    def __iter__(self):
        return iter(self._items)

    def __len__(self):
        """Number of integers covered, not number of intervals."""
        return sum(end - start for start, end in self._items)

    def __contains__(self, point):
        i = bisect_right(self._items, (point, float("inf"))) - 1
        return i >= 0 and self._items[i][0] <= point < self._items[i][1]

    def add(self, start, end):
        """Add [start, end). Overlapping and adjacent intervals are merged."""
        if start >= end:
            raise ValueError("empty interval")
        kept = []
        for s, e in self._items:
            if e < start or s > end:
                kept.append((s, e))
            else:
                start, end = min(s, start), max(e, end)
        kept.append((start, end))
        kept.sort()
        self._items = kept

    def remove(self, start, end):
        """Remove [start, end), splitting intervals when needed. Removing nothing is fine."""
        if start >= end:
            raise ValueError("empty interval")
        kept = []
        for s, e in self._items:
            if s < start:
                kept.append((s, min(e, start)))
            if e > end:
                kept.append((max(s, end), e))
        self._items = kept

    def gaps(self, start, end):
        """Return the uncovered parts of [start, end) as a list of pairs."""
        result, cursor = [], start
        for s, e in self._items:
            if e <= start:
                continue
            if s >= end:
                break
            if s > cursor:
                result.append((cursor, s))
            cursor = max(cursor, e)
        if cursor < end:
            result.append((cursor, end))
        return result
