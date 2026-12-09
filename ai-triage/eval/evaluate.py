"""Score the pipeline against labelled incidents.

Detection: an incident is found if a detected window overlaps its label.
Reports precision, recall, time-to-detect, and classification accuracy for the
rules baseline, and for a free LLM when --llm is passed (default provider: Groq free tier).
  python eval/synth_logs.py --out /tmp/s.log --labels /tmp/l.json
  python -m eval.evaluate /tmp/s.log /tmp/l.json [--llm --provider groq|gemini|ollama]
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime

from ai_triage.cli import run


def evaluate(log, labels_path, use_llm=False, provider=None):
    labels = json.load(open(labels_path))
    for l in labels:
        l["start"], l["end"] = datetime.fromisoformat(l["start"]), datetime.fromisoformat(l["end"])
    results = run(log, use_llm, provider=provider)
    det = []
    for r in results:
        s, e = r["window"].split(" to ")
        ws = datetime.strptime(s, "%Y-%m-%d %H:%M")
        we = ws.replace(hour=int(e[:2]), minute=int(e[3:]))
        det.append((ws, we, r["report"]["category"]))

    tp_det, found, rows = set(), 0, []
    for l in labels:
        hit = next(((i, d) for i, d in enumerate(det)
                    if d[0] <= l["end"] and d[1] >= l["start"].replace(second=0)), None)
        if hit:
            found += 1
            tp_det.add(hit[0])
            ttd = (hit[1][0] - l["start"].replace(second=0)).total_seconds() / 60
            rows.append((l["fault"], hit[1][2], ttd))
        else:
            rows.append((l["fault"], "MISSED", None))
    precision = len(tp_det) / len(det) if det else 0.0
    recall = found / len(labels)
    acc = sum(1 for f, p, _ in rows if f == p) / len(labels)
    return {"detected_windows": len(det), "precision": round(precision, 2),
            "recall": round(recall, 2), "classification_accuracy": round(acc, 2),
            "per_incident": [{"truth": f, "predicted": p, "minutes_to_detect": t} for f, p, t in rows]}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("log"); ap.add_argument("labels"); ap.add_argument("--llm", action="store_true")
    ap.add_argument("--provider", choices=["ollama", "groq", "gemini", "rules"])
    a = ap.parse_args()
    print(json.dumps(evaluate(a.log, a.labels, a.llm, a.provider), indent=2))
