"""Metrics anomaly detection on the per-minute features.

Default method: rolling robust z-score (median / MAD over the previous
`baseline` minutes). It needs no training, explains itself ("p95 is 9.1 MADs
above normal") and works on one day of logs. Optional: Isolation Forest
(scikit-learn) as a multivariate comparison for the evaluation notebook.
"""
from __future__ import annotations

import statistics
from dataclasses import dataclass, field
from datetime import datetime

from .features import FEATURES, Bucket

# Absolute floors so tiny wiggles on a quiet system are not called incidents.
# GUESS: tuned on synthetic data only, re-tune on the real sample-logs file.
MIN_DELTA = {"error_rate": 0.05, "p95_ms": 500.0, "errors_5xx": 2, "errors_401": 3,
             "warn_count": 5, "requests": 1e9}  # requests: informational only


@dataclass
class Incident:
    start: datetime
    end: datetime
    buckets: list[Bucket] = field(default_factory=list)
    reasons: dict[str, float] = field(default_factory=dict)  # feature -> max z

    @property
    def score(self) -> float:
        return max(self.reasons.values()) if self.reasons else 0.0


def _robust_z(x: float, hist: list[float]) -> float:
    med = statistics.median(hist)
    mad = statistics.median(abs(h - med) for h in hist) or 1e-9
    return (x - med) / (1.4826 * mad)


def score_buckets(buckets: list[Bucket], baseline: int = 30, z_thresh: float = 4.0):
    """Yield (bucket, {feature: z}) for each anomalous bucket."""
    feats = [b.features() for b in buckets]
    for i, (b, f) in enumerate(zip(buckets, feats)):
        hist = feats[max(0, i - baseline):i]
        if len(hist) < 5:
            continue
        hits = {}
        for name in FEATURES:
            series = [h[name] for h in hist]
            delta = f[name] - statistics.median(series)
            z = _robust_z(f[name], series)
            if z >= z_thresh and delta >= MIN_DELTA[name]:
                hits[name] = round(min(z, 999.0), 1)
        if hits:
            yield b, hits


def _bad_requests(inc: "Incident") -> float:
    return sum(b.features()["errors_5xx"] + b.features()["errors_401"] for b in inc.buckets)


def detect(buckets: list[Bucket], baseline: int = 30, z_thresh: float = 4.0,
           gap_minutes: int = 2, min_bad: int = 3) -> list[Incident]:
    """Merge anomalous minutes that are close together into incidents.

    A lone minute driven only by error counts with fewer than `min_bad` failed requests
    is dropped: one random 500 on a quiet system is not an incident (found by the v2
    eval, scenario s8)."""
    incidents: list[Incident] = []
    for b, hits in score_buckets(buckets, baseline, z_thresh):
        last = incidents[-1] if incidents else None
        if last and (b.start - last.end).total_seconds() <= gap_minutes * 60:
            last.end = b.start
            last.buckets.append(b)
            for k, v in hits.items():
                last.reasons[k] = max(v, last.reasons.get(k, 0))
        else:
            incidents.append(Incident(b.start, b.start, [b], dict(hits)))
    error_only = {"error_rate", "errors_5xx", "errors_401"}
    return [i for i in incidents
            if not (len(i.buckets) == 1 and set(i.reasons) <= error_only and _bad_requests(i) < min_bad)]


def detect_iforest(buckets: list[Bucket], contamination: float = 0.03) -> list[datetime]:
    """Optional multivariate baseline for comparison (needs scikit-learn)."""
    from sklearn.ensemble import IsolationForest  # type: ignore

    X = [[b.features()[n] for n in FEATURES] for b in buckets]
    labels = IsolationForest(contamination=contamination, random_state=0).fit_predict(X)
    return [b.start for b, l in zip(buckets, labels) if l == -1]
