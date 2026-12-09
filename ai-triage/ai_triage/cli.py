"""Usage:
  python -m ai_triage.cli sample-logs/order-service.log                 # rules only
  python -m ai_triage.cli logs/order-service.log --llm                   # Groq free tier
  python -m ai_triage.cli logs/order-service.log --llm --provider gemini # Gemini free tier
  python -m ai_triage.cli logs/order-service.log --llm --json out.json
"""
from __future__ import annotations

import argparse
import json
import sys

from .context import build_context
from .detector import detect
from .features import bucketize
from .llm import offline_report, triage
from .parser import parse_file


def run(path: str, use_llm: bool, baseline: int = 30, z: float = 4.0,
        provider: str | None = None) -> list[dict]:
    events = parse_file(path)
    buckets = bucketize(events)
    incidents = detect(buckets, baseline=baseline, z_thresh=z)
    out = []
    for inc in incidents:
        i0 = buckets.index(inc.buckets[0])
        before = [b.features() for b in buckets[max(0, i0 - baseline):i0]]
        ctx = build_context(inc, events, before)
        report = triage(ctx, provider) if use_llm else offline_report(ctx)
        out.append({"window": ctx["window"], "score": inc.score,
                    "report": report.model_dump(), "context": ctx})
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="AI log triage for order-support-lab")
    ap.add_argument("logfile")
    ap.add_argument("--llm", action="store_true", help="use a free LLM for the triage summary")
    ap.add_argument("--provider", choices=["ollama", "groq", "gemini", "rules"],
                    help="default: $TRIAGE_PROVIDER or groq")
    ap.add_argument("--baseline", type=int, default=30, help="minutes of history per point")
    ap.add_argument("--z", type=float, default=4.0, help="robust z-score threshold")
    ap.add_argument("--json", help="write full results to this file")
    a = ap.parse_args(argv)

    results = run(a.logfile, a.llm, a.baseline, a.z, a.provider)
    if a.json:  # write first, so a console problem never loses the results
        with open(a.json, "w", encoding="utf-8") as fh:
            json.dump(results, fh, indent=2, default=str)
    # Windows consoles default to cp1252; LLM text can hold characters it cannot show.
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    if not results:
        print("No anomalies found.")
    for r in results:
        rep = r["report"]
        print(f"\n=== {r['window']}  score={r['score']}")
        print(f"{rep['title']}\n  category={rep['category']} priority={rep['priority']} "
              f"runbook={rep['runbook']} escalate={rep['escalate_to']}  [by {rep['source']}]")
        for ev in rep["evidence"]:
            print(f"  - {ev}")
        for i, step in enumerate(rep["next_steps"], 1):
            print(f"  {i}. {step}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
