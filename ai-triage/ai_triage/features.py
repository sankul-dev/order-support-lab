"""Turn events into a per-minute time series of support-relevant features."""
from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timedelta

from .parser import LogEvent

FEATURES = ["requests", "error_rate", "p95_ms", "errors_5xx", "errors_401", "warn_count"]


@dataclass
class Bucket:
    start: datetime
    events: list[LogEvent] = field(default_factory=list)

    def features(self) -> dict[str, float]:
        http = [e for e in self.events if e.event == "http_request"]
        n = len(http)
        s5 = sum(1 for e in http if (e.status or 0) >= 500)
        s401 = sum(1 for e in http if e.status == 401)
        durs = sorted(e.duration_ms for e in http if e.duration_ms is not None)
        p95 = durs[min(len(durs) - 1, int(0.95 * len(durs)))] if durs else 0.0
        return {
            "requests": float(n),
            "error_rate": (s5 + s401) / n if n else 0.0,
            "p95_ms": float(p95),
            "errors_5xx": float(s5),
            "errors_401": float(s401),
            "warn_count": float(sum(1 for e in self.events
                                     if e.level in ("WARN", "ERROR") and e.logger != "admin")),
        }

    def signature_counts(self) -> Counter:
        from .signatures import signature
        return Counter(signature(e) for e in self.events if e.level in ("WARN", "ERROR"))


def bucketize(events: list[LogEvent], minutes: int = 1) -> list[Bucket]:
    """Group events into fixed windows. Empty windows are kept so gaps are visible."""
    if not events:
        return []
    width = timedelta(minutes=minutes)
    by_key: dict[datetime, list[LogEvent]] = defaultdict(list)
    for e in events:
        key = e.ts.replace(second=0, microsecond=0)
        key -= timedelta(minutes=key.minute % minutes)
        by_key[key].append(e)
    start, end = min(by_key), max(by_key)
    out, t = [], start
    while t <= end:
        out.append(Bucket(t, by_key.get(t, [])))
        t += width
    return out
