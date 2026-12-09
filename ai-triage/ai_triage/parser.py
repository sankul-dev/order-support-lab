"""Parse order-service.log lines into structured events.

Line format (taken from the lab README):
  2026-11-24 11:45:44.008 ERROR [05bee14a] orders - payment_failed order_id=214 error=gateway_timeout
Lines that do not start with a timestamp (e.g. Java stack-trace lines) are
attached to the previous event as `extra` text.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime
from typing import Iterable, Iterator

LINE_RE = re.compile(
    r"^(?P<ts>\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}\.\d{3})\s+"
    r"(?P<level>[A-Z]+)\s+\[(?P<rid>[^\]]*)\]\s+(?P<logger>\S+)\s+-\s+"
    r"(?P<msg>.*)$"
)
KV_RE = re.compile(r"(\w+)=(\S+)")


@dataclass
class LogEvent:
    ts: datetime
    level: str
    request_id: str
    logger: str
    event: str            # first word of the message, e.g. "payment_failed"
    fields: dict[str, str]
    raw: str
    extra: list[str] = field(default_factory=list)  # stack-trace lines

    @property
    def status(self) -> int | None:
        s = self.fields.get("status")
        return int(s) if s and s.isdigit() else None

    @property
    def duration_ms(self) -> float | None:
        d = self.fields.get("duration_ms")
        try:
            return float(d) if d is not None else None
        except ValueError:
            return None


def parse_lines(lines: Iterable[str]) -> Iterator[LogEvent]:
    current: LogEvent | None = None
    for line in lines:
        line = line.rstrip("\n")
        m = LINE_RE.match(line)
        if not m:
            if current is not None and line.strip():
                current.extra.append(line)
            continue
        if current is not None:
            yield current
        msg = m["msg"]
        current = LogEvent(
            ts=datetime.strptime(m["ts"], "%Y-%m-%d %H:%M:%S.%f"),
            level=m["level"],
            request_id=m["rid"],
            logger=m["logger"],
            event=msg.split(" ", 1)[0],
            fields=dict(KV_RE.findall(msg)),
            raw=line,
        )
    if current is not None:
        yield current


def parse_file(path: str) -> list[LogEvent]:
    with open(path, encoding="utf-8", errors="replace") as fh:
        return list(parse_lines(fh))
