"""
Log analyzer for the order service.

Reads the backend log, prints an incident-style summary, and exports
every API request to a CSV you can open in Excel or Power BI.

    python scripts/log_analyzer.py sample-logs/order-service.log
    python scripts/log_analyzer.py logs/order-service.log --csv requests.csv
"""
import argparse
import csv
import re
from collections import Counter, defaultdict
from datetime import datetime

LINE = re.compile(r"^(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})\.\d{3} (\w+)\s+\[([^\]]+)\] (\w+) - (.*)$")
HTTP = re.compile(r"method=(\w+) path=(\S+) status=(\d{3}) duration_ms=(\d+) user=(\S+)")


def normalise(path: str) -> str:
    """/api/orders/123/pay -> /api/orders/{id}/pay so endpoints can be grouped."""
    return re.sub(r"/\d+", "/{id}", path)


def parse(path):
    requests, events = [], []
    with open(path, encoding="utf-8") as f:
        for raw in f:
            m = LINE.match(raw.rstrip("\n"))
            if not m:
                continue  # stack-trace lines etc.
            ts, level, req_id, logger, msg = m.groups()
            when = datetime.strptime(ts, "%Y-%m-%d %H:%M:%S")
            h = HTTP.search(msg)
            if logger == "http" and h:
                method, p, status, ms, user = h.groups()
                requests.append({
                    "timestamp": ts, "request_id": req_id, "method": method,
                    "endpoint": normalise(p), "path": p, "status": int(status),
                    "duration_ms": int(ms), "user": user,
                })
            elif level in ("WARN", "ERROR"):
                events.append((when, level, req_id, logger, msg))
    return requests, events


def p95(values):
    if not values:
        return 0
    values = sorted(values)
    return values[min(len(values) - 1, int(round(0.95 * (len(values) - 1))))]


def incident_windows(requests, gap_minutes=10):
    """Groups 5xx errors that are close together into incident windows."""
    errors = [r for r in requests if r["status"] >= 500]
    windows = []
    for r in errors:
        t = datetime.strptime(r["timestamp"], "%Y-%m-%d %H:%M:%S")
        if windows and (t - windows[-1]["end"]).total_seconds() <= gap_minutes * 60:
            windows[-1]["end"] = t
            windows[-1]["count"] += 1
            windows[-1]["endpoints"][r["endpoint"]] += 1
        else:
            windows.append({"start": t, "end": t, "count": 1, "endpoints": Counter({r["endpoint"]: 1})})
    return windows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("logfile")
    ap.add_argument("--csv", default="requests.csv", help="where to write the request CSV")
    args = ap.parse_args()

    requests, events = parse(args.logfile)
    if not requests:
        print("No API requests found in", args.logfile)
        return

    total = len(requests)
    errors_5xx = sum(r["status"] >= 500 for r in requests)
    errors_4xx = sum(400 <= r["status"] < 500 for r in requests)
    print(f"\n=== Summary: {args.logfile} ===")
    print(f"Period        : {requests[0]['timestamp']} -> {requests[-1]['timestamp']}")
    print(f"API requests  : {total}")
    print(f"5xx errors    : {errors_5xx} ({100 * errors_5xx / total:.1f}%)")
    print(f"4xx errors    : {errors_4xx} ({100 * errors_4xx / total:.1f}%)")

    print("\n--- Per endpoint ---")
    print(f"{'endpoint':32s} {'calls':>6s} {'5xx':>5s} {'4xx':>5s} {'avg ms':>8s} {'p95 ms':>8s}")
    by_ep = defaultdict(list)
    for r in requests:
        by_ep[(r["method"], r["endpoint"])].append(r)
    for (method, ep), rs in sorted(by_ep.items(), key=lambda kv: -len(kv[1])):
        d = [r["duration_ms"] for r in rs]
        print(f"{method + ' ' + ep:32s} {len(rs):6d} {sum(r['status'] >= 500 for r in rs):5d} "
              f"{sum(400 <= r['status'] < 500 for r in rs):5d} {sum(d) / len(d):8.0f} {p95(d):8d}")

    print("\n--- Top warning / error messages ---")
    kinds = Counter()
    for _, level, _, _, msg in events:
        key = re.sub(r"(order_id|id|user|expired_at|amount|timeout_ms)=\S+", "", msg)
        key = re.sub(r"(path|duration_ms|status|method)=\S+", "", key)
        key = re.sub(r"\s+", " ", key).strip()[:90]
        if not key.startswith("http_request"):
            kinds[(level, key)] += 1
    for (level, key), n in kinds.most_common(8):
        print(f"{n:5d}  {level:5s} {key}")

    print("\n--- Incident windows (5xx errors close together) ---")
    windows = incident_windows(requests)
    if not windows:
        print("None")
    for w in windows:
        eps = ", ".join(f"{e} x{n}" for e, n in w["endpoints"].most_common())
        print(f"{w['start']:%H:%M:%S} -> {w['end']:%H:%M:%S}  {w['count']} errors  [{eps}]")

    slow = [r for r in requests if r["duration_ms"] > 2000]
    if slow:
        print(f"\n--- Slow requests (> 2 s): {len(slow)} ---")
        print(f"First: {slow[0]['timestamp']}  Last: {slow[-1]['timestamp']}  "
              f"Endpoints: {dict(Counter(r['endpoint'] for r in slow))}")

    with open(args.csv, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(requests[0].keys()))
        w.writeheader()
        w.writerows(requests)
    print(f"\nWrote {total} rows to {args.csv} (open in Excel / Power BI)\n")


if __name__ == "__main__":
    main()
