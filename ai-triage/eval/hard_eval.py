"""Score rules vs a free LLM on the hard scenarios and write a markdown results table.

  python -m eval.hard_scenarios --outdir hard
  python -m eval.hard_eval hard                     # rules only
  python -m eval.hard_eval hard --llm               # + Groq (needs GROQ_API_KEY)

Scoring per scenario:
  detected      a window overlaps the labelled incident (s8: no window at all is correct)
  false_alarms  windows that do not overlap the incident
  correct       the category of the overlapping window is in the accepted set
  both_named    s1 only: the title/probable cause names both the payment and the slowness problem
"""
from __future__ import annotations

import argparse
import json
import os
import time
from datetime import datetime

from ai_triage.cli import run


def _windows(results):
    out = []
    for r in results:
        s, e = r["window"].split(" to ")
        ws = datetime.strptime(s, "%Y-%m-%d %H:%M")
        out.append((ws, ws.replace(hour=int(e[:2]), minute=int(e[3:])), r["report"]))
    return out


def score(name, lab, results):
    wins = _windows(results)
    if lab["start"] is None:
        return {"scenario": name, "detected": len(wins) == 0, "false_alarms": len(wins),
                "predicted": "-", "correct": len(wins) == 0, "both_named": None, "source": "-"}
    s, e = datetime.fromisoformat(lab["start"]), datetime.fromisoformat(lab["end"])
    hits = [w for w in wins if w[0] <= e and w[1] >= s.replace(second=0)]
    fa = len(wins) - len(hits)
    if not hits:
        return {"scenario": name, "detected": False, "false_alarms": fa, "predicted": "MISSED",
                "correct": False, "both_named": None, "minutes_to_detect": None, "source": "-"}
    w = hits[0]
    rep = w[2]
    text = (rep["title"] + " " + rep["probable_cause"]).lower()  # the conclusion, not the raw evidence
    both = None
    if len(lab["faults"]) > 1:
        both = ("payment" in text or "502" in text) and ("slow" in text or "latency" in text or "p95" in text)
    return {"scenario": name, "detected": True, "false_alarms": fa, "predicted": rep["category"],
            "correct": rep["category"] in lab["accept"], "both_named": both,
            "minutes_to_detect": (w[0] - s.replace(second=0)).total_seconds() / 60,
            "source": rep.get("source", "")}


def evaluate_dir(d, use_llm=False, provider=None):
    labels = json.load(open(os.path.join(d, "labels.json")))
    rows = []
    for name, lab in labels.items():
        t0 = time.time()
        res = run(os.path.join(d, f"{name}.log"), use_llm, provider=provider)
        row = score(name, lab, res)
        row["seconds"] = round(time.time() - t0, 1)
        row["expected"] = "/".join(lab["accept"]) or "no alert"
        row["description"] = lab["description"]
        rows.append(row)
    return rows


def summary(rows):
    n = len(rows)
    return {"detected": sum(r["detected"] for r in rows), "correct": sum(r["correct"] for r in rows),
            "false_alarms": sum(r["false_alarms"] for r in rows), "of": n}


def to_markdown(rule_rows, llm_rows=None):
    hdr = "| Scenario | Expected | Rules | " + ("LLM | " if llm_rows else "") + "\n"
    hdr += "|---|---|---|" + ("---|" if llm_rows else "") + "\n"
    def cell(r):
        mark = "✅" if r["correct"] else "❌"
        extra = f", {r['false_alarms']} false alarm(s)" if r["false_alarms"] else ""
        both = " (names both)" if r.get("both_named") else (" (names one)" if r.get("both_named") is False else "")
        return f"{mark} {r['predicted']}{both}{extra}"
    body = ""
    for i, r in enumerate(rule_rows):
        body += f"| {r['scenario']}: {r['description']} | {r['expected']} | {cell(r)} | "
        if llm_rows:
            body += f"{cell(llm_rows[i])} | "
        body += "\n"
    s = summary(rule_rows)
    foot = f"\nRules: {s['correct']}/{s['of']} correct, {s['false_alarms']} false alarms."
    if llm_rows:
        s2 = summary(llm_rows)
        fell_back = sum(1 for r in llm_rows if str(r["source"]).startswith("rules"))
        foot += f"\nLLM: {s2['correct']}/{s2['of']} correct, {s2['false_alarms']} false alarms"
        foot += f" ({fell_back} answer(s) fell back to rules)." if fell_back else "."
        if fell_back:
            errs = {r["source"] for r in llm_rows if str(r["source"]).startswith("rules")}
            foot += "\nWARNING: the LLM did not answer, so the LLM column is not a real result. Error: " + "; ".join(errs)
    return hdr + body + foot + "\n"


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("dir")
    ap.add_argument("--llm", action="store_true")
    ap.add_argument("--provider", choices=["groq", "gemini", "ollama"])
    ap.add_argument("--out", default=None, help="markdown file (default: <dir>/results.md)")
    a = ap.parse_args()
    rules = evaluate_dir(a.dir)
    llm = evaluate_dir(a.dir, True, a.provider) if a.llm else None
    md = to_markdown(rules, llm)
    out = a.out or os.path.join(a.dir, "results.md")
    with open(out, "w", encoding="utf-8") as fh:
        fh.write(md)
    with open(out.replace(".md", ".json"), "w") as fh:
        json.dump({"rules": rules, "llm": llm}, fh, indent=2, default=str)
    print(md.encode("ascii", "replace").decode() if os.name == "nt" else md)
    print(f"saved {out}")
