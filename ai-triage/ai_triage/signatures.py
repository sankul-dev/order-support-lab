"""Collapse log lines into templates ("signatures") by masking variable parts,
so 500 payment failures become one line with a count. Simple Drain-style idea."""
from __future__ import annotations

import re

from .parser import LogEvent

# keys whose values are identifiers / numbers and should be masked
VOLATILE_KEYS = {"order_id", "user", "duration_ms", "timeout_ms", "amount", "id", "rows", "elapsed_ms"}
NUM_RE = re.compile(r"\b\d+\b")


def signature(e: LogEvent) -> str:
    parts = [e.level, e.logger, e.event]
    for k, v in sorted(e.fields.items()):
        if k in VOLATILE_KEYS:
            parts.append(f"{k}=<*>")
        elif k == "path":
            parts.append(f"path={NUM_RE.sub('<id>', v)}")
        else:
            parts.append(f"{k}={v}")
    if e.extra:  # first stack-trace line usually names the exception
        parts.append("| " + NUM_RE.sub("<n>", e.extra[0].strip())[:120])
    return " ".join(parts)
