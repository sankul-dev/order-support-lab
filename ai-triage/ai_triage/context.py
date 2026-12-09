"""Build the compact evidence pack that is sent to the LLM for one incident.

Raw logs are never sent in bulk: only feature deltas, top signatures, a few
sample request traces (all lines of one request ID), and fault toggles.
"""
from __future__ import annotations

from collections import Counter

from .detector import Incident
from .parser import LogEvent
from .signatures import signature


def build_context(incident: Incident, all_events: list[LogEvent], before: list[dict],
                  max_sigs: int = 8, max_traces: int = 3,
                  include_toggles: bool = False) -> dict:
    inc_events = [e for b in incident.buckets for e in b.events]
    sigs = Counter(signature(e) for e in inc_events if e.level in ("WARN", "ERROR") and e.logger != "admin")
    during = [b.features() for b in incident.buckets]

    def avg(rows, k):
        return round(sum(r[k] for r in rows) / len(rows), 3) if rows else 0.0

    feats = {k: {"normal": avg(before, k), "during": avg(during, k)} for k in during[0]}

    # sample failing request IDs, then pull every line for those IDs (end-to-end trace)
    failing = [e.request_id for e in inc_events
               if e.level == "ERROR" and e.request_id not in ("", "-")]
    traces = {}
    for rid in list(dict.fromkeys(failing))[:max_traces]:
        traces[rid] = [e.raw + ("\n  " + "\n  ".join(e.extra[:4]) if e.extra else "")
                       for e in all_events if e.request_id == rid]

    toggles = [e.raw for e in all_events
               if e.event == "fault_toggled" and e.ts <= incident.end]

    return {
        "window": f"{incident.start:%Y-%m-%d %H:%M} to {incident.end:%H:%M}",
        "minutes": len(incident.buckets),
        "anomalous_features_z": incident.reasons,
        "features_normal_vs_during": feats,
        "top_error_signatures": [{"count": c, "signature": s} for s, c in sigs.most_common(max_sigs)],
        "sample_request_traces": traces,
        # Off by default: the toggle line gives the answer away, real systems don't have it.
        **({"recent_fault_toggles": toggles[-3:]} if include_toggles else {}),
    }
