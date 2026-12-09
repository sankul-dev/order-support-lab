"""Offline rule-based classifier. Runs with no API key, and is the baseline the
LLM must beat in the evaluation."""
from __future__ import annotations


def classify(ctx: dict) -> tuple[str, float]:
    sigs = " ".join(s["signature"] for s in ctx["top_error_signatures"])
    z = ctx["anomalous_features_z"]
    if "payment_failed" in sigs or "status=502" in sigs:
        return "PAYMENT_GATEWAY", 0.9
    if "token_expired" in sigs or "errors_401" in z:
        return "SHORT_SESSION", 0.8
    if "Exception" in sigs or ("status=500" in sigs):
        return "DB_ERROR", 0.8
    if "slow_query" in sigs or "p95_ms" in z:
        return "SLOW_ORDERS", 0.7
    return "UNKNOWN", 0.3
