"""Generate a labelled synthetic order-service.log in the lab's format.

GUESS: event names for the slow / session / DB faults (slow_query,
token_expired, order_lookup_failed + stack trace) are inferred from the README,
because the real backend services and sample-logs were not uploaded.
Compare with the real sample-logs/order-service.log and adjust.
"""
from __future__ import annotations

import argparse
import json
import random
from datetime import datetime, timedelta

USERS = ["priya", "rahul", "support", "anita", "vikram"]


def rid(r): return f"{r.getrandbits(32):08x}"


def gen(start: datetime, hours: float, incidents: list[dict], seed: int = 7, rpm: int = 20):
    r = random.Random(seed)
    lines = []
    t, end = start, start + timedelta(hours=hours)

    def active(ts):
        for inc in incidents:
            if inc["start"] <= ts < inc["end"]:
                return inc["fault"]
        return None

    def L(ts, lvl, req, logger, msg):
        lines.append(f"{ts:%Y-%m-%d %H:%M:%S}.{ts.microsecond // 1000:03d} {lvl:<5} [{req}] {logger} - {msg}")

    pending = sorted(incidents, key=lambda i: i["start"])
    while t < end:
        t += timedelta(seconds=r.expovariate(rpm / 60))
        while pending and pending[0]["start"] <= t:  # operator toggle (hidden from LLM by default)
            inc = pending.pop(0)
            L(inc["start"], "WARN", "-", "admin", f"fault_toggled fault={inc['fault']} on=true")
        fault, req, user = active(t), rid(r), r.choice(USERS)
        kind = r.choices(["list", "get", "pay", "create"], [5, 3, 2, 1])[0]
        if kind == "list":
            dur = r.randint(20, 120)
            if fault == "SLOW_ORDERS":
                dur = r.randint(3400, 3700)
                L(t, "WARN", req, "orders", f"slow_query query=findAllOrders elapsed_ms={dur - 20}")
            if fault == "SHORT_SESSION" and r.random() < 0.6:
                L(t, "WARN", req, "auth", f"token_rejected user={user} reason=token_expired")
                L(t, "WARN", req, "http", f"http_request method=GET path=/api/orders status=401 duration_ms=3 user={user}")
                continue
            L(t, "INFO", req, "http", f"http_request method=GET path=/api/orders status=200 duration_ms={dur} user={user}")
        elif kind == "get":
            oid = r.randint(100, 400)
            if fault == "DB_ERROR":
                L(t, "ERROR", req, "orders", f"order_lookup_failed order_id={oid} error=DataAccessResourceFailureException")
                lines.append("org.springframework.dao.DataAccessResourceFailureException: Unable to acquire JDBC Connection")
                lines.append("\tat com.supportlab.orders.web.OrderService.get(OrderService.java:58)")
                L(t, "ERROR", req, "http", f"http_request method=GET path=/api/orders/{oid} status=500 duration_ms={r.randint(30, 90)} user={user}")
            else:
                L(t, "INFO", req, "http", f"http_request method=GET path=/api/orders/{oid} status=200 duration_ms={r.randint(10, 60)} user={user}")
        elif kind == "pay":
            oid = r.randint(100, 400)
            if fault == "PAYMENT_GATEWAY":
                L(t, "ERROR", req, "orders", f"payment_failed order_id={oid} provider=MockPay error=gateway_timeout timeout_ms=5000")
                L(t, "ERROR", req, "http", f"http_request method=POST path=/api/orders/{oid}/pay status=502 duration_ms=5010 user={user}")
            elif r.random() < 0.02:  # normal background noise: card declined
                L(t, "WARN", req, "orders", f"payment_declined order_id={oid} provider=MockPay error=card_declined")
                L(t, "WARN", req, "http", f"http_request method=POST path=/api/orders/{oid}/pay status=402 duration_ms=220 user={user}")
            else:
                L(t, "INFO", req, "orders", f"payment_success order_id={oid} provider=MockPay")
                L(t, "INFO", req, "http", f"http_request method=POST path=/api/orders/{oid}/pay status=200 duration_ms={r.randint(150, 400)} user={user}")
        else:
            L(t, "INFO", req, "http", f"http_request method=POST path=/api/orders status=201 duration_ms={r.randint(20, 80)} user={user}")
    return lines


def default_incidents(start: datetime) -> list[dict]:
    spec = [(60, 15, "SLOW_ORDERS"), (130, 12, "PAYMENT_GATEWAY"),
            (200, 10, "SHORT_SESSION"), (280, 8, "DB_ERROR")]
    return [{"fault": f, "start": start + timedelta(minutes=m),
             "end": start + timedelta(minutes=m + d)} for m, d, f in spec]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="synthetic.log")
    ap.add_argument("--labels", default="synthetic_labels.json")
    ap.add_argument("--seed", type=int, default=7)
    a = ap.parse_args()
    start = datetime(2026, 11, 24, 9, 0)
    incs = default_incidents(start)
    lines = gen(start, 6, incs, seed=a.seed)
    open(a.out, "w").write("\n".join(lines) + "\n")
    json.dump([{**i, "start": i["start"].isoformat(), "end": i["end"].isoformat()} for i in incs],
              open(a.labels, "w"), indent=2)
    print(f"wrote {len(lines)} lines to {a.out}")


if __name__ == "__main__":
    main()
