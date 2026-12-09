"""Harder, messier labelled test scenarios (v2 eval).

The first synthetic log had 4 clean, separate faults: rules and LLM both scored 100%.
These 8 scenarios are built to separate "matches keywords" from "understands the
incident". Each scenario is its own 4-hour log with at most one incident window.

  python -m eval.hard_scenarios --outdir hard/      # writes hard/<name>.log + hard/labels.json

GUESS: event names for the new faults (disk full, brute force, pool exhaustion) are
invented in the same style as the lab's README; they are not from the real app.
"""
from __future__ import annotations

import argparse
import json
import os
import random
from datetime import datetime, timedelta

USERS = ["priya", "rahul", "support", "anita", "vikram", "meera", "arjun"]
START = datetime(2026, 11, 25, 9, 0)

# name: (faults, start_min, minutes, accept categories, description)
SCENARIOS = {
    "s1_overlap": (["PAYMENT_GATEWAY", "SLOW_ORDERS"], 120, 15, ["PAYMENT_GATEWAY", "SLOW_ORDERS"],
                   "Two faults at once: payment 502s AND slow order list"),
    "s2_slow_rampup": (["SLOW_RAMP"], 100, 45, ["SLOW_ORDERS"],
                       "Latency creeps up over 45 min (100 ms to 3.5 s); slow_query warnings only near the end"),
    "s3_partial_payment": (["PAYMENT_PARTIAL"], 120, 20, ["PAYMENT_GATEWAY"],
                           "Only ~15% of payments fail with 502 (partial outage)"),
    "s4_disk_full_new": (["DISK_FULL"], 120, 12, ["UNKNOWN"],
                         "New fault not in the catalogue: disk full, creating orders returns 500 IOException"),
    "s5_login_bruteforce": (["BRUTE_FORCE"], 120, 10, ["UNKNOWN"],
                            "Look-alike: burst of failed logins (401 bad_credentials) - security issue, not session expiry"),
    "s6_card_declines": (["DECLINE_SPIKE"], 120, 15, ["UNKNOWN"],
                         "Look-alike: card declines (402) spike - bank side, gateway is healthy"),
    "s7_db_pool": (["DB_POOL"], 120, 12, ["DB_ERROR"],
                   "DB connection pool exhausted: order details slow (3 s) then 500 SQLTransientConnectionException"),
    "s8_noisy_no_incident": ([], 0, 0, [],
                             "No incident: lunch traffic burst x3 and rare one-off 500s. Any alert is a false alarm"),
}


def rid(r):
    return f"{r.getrandbits(32):08x}"


def gen(faults, inc_start, inc_end, seed=11, hours=4, rpm=20, noisy=False):
    r = random.Random(seed)
    lines = []
    t, end = START, START + timedelta(hours=hours)

    def L(ts, lvl, req, logger, msg):
        lines.append(f"{ts:%Y-%m-%d %H:%M:%S}.{ts.microsecond // 1000:03d} {lvl:<5} [{req}] {logger} - {msg}")

    while t < end:
        rate = rpm * (3 if noisy and 180 <= (t - START).total_seconds() / 60 < 200 else 1)
        t += timedelta(seconds=r.expovariate(rate / 60))
        on = set(faults) if inc_start <= t < inc_end else set()
        frac = (t - inc_start) / (inc_end - inc_start) if on else 0.0
        req, user = rid(r), r.choice(USERS)

        if "BRUTE_FORCE" in on and r.random() < 0.8:  # attacker requests on top of normal traffic
            L(t, "WARN", req, "auth", "login_failed user=admin reason=bad_credentials")
            L(t, "WARN", req, "http", "http_request method=POST path=/api/auth/login status=401 duration_ms=4 user=admin")
            continue

        kind = r.choices(["list", "get", "pay", "create"], [5, 3, 2, 1])[0]
        if kind == "list":
            dur = r.randint(20, 120)
            if "SLOW_ORDERS" in on:
                dur = r.randint(3400, 3700)
            if "SLOW_RAMP" in on:
                dur = int(100 + 3400 * frac + r.randint(-50, 50))
            if dur > 2000:
                L(t, "WARN", req, "orders", f"slow_query query=findAllOrders elapsed_ms={dur - 20}")
            L(t, "INFO", req, "http", f"http_request method=GET path=/api/orders status=200 duration_ms={dur} user={user}")
        elif kind == "get":
            oid = r.randint(100, 400)
            if "DB_POOL" in on and r.random() < 0.7:
                L(t, "ERROR", req, "orders", f"order_lookup_failed order_id={oid} error=SQLTransientConnectionException")
                lines.append("java.sql.SQLTransientConnectionException: HikariPool-1 - Connection is not available, request timed out after 3000ms.")
                lines.append("\tat com.zaxxer.hikari.pool.HikariPool.createTimeoutException(HikariPool.java:696)")
                L(t, "ERROR", req, "http", f"http_request method=GET path=/api/orders/{oid} status=500 duration_ms={r.randint(3000, 3020)} user={user}")
            elif noisy and r.random() < 0.004:  # rare one-off error, normal life
                L(t, "ERROR", req, "orders", f"order_lookup_failed order_id={oid} error=NullPointerException")
                lines.append("java.lang.NullPointerException: Cannot invoke \"String.trim()\" because \"note\" is null")
                L(t, "ERROR", req, "http", f"http_request method=GET path=/api/orders/{oid} status=500 duration_ms=12 user={user}")
            else:
                L(t, "INFO", req, "http", f"http_request method=GET path=/api/orders/{oid} status=200 duration_ms={r.randint(10, 60)} user={user}")
        elif kind == "pay":
            oid = r.randint(100, 400)
            fail = ("PAYMENT_GATEWAY" in on) or ("PAYMENT_PARTIAL" in on and r.random() < 0.15)
            decline = 0.6 if "DECLINE_SPIKE" in on else 0.02
            if fail:
                L(t, "ERROR", req, "orders", f"payment_failed order_id={oid} provider=MockPay error=gateway_timeout timeout_ms=5000")
                L(t, "ERROR", req, "http", f"http_request method=POST path=/api/orders/{oid}/pay status=502 duration_ms=5010 user={user}")
            elif r.random() < decline:
                L(t, "WARN", req, "orders", f"payment_declined order_id={oid} provider=MockPay error=card_declined issuer_response=do_not_honor")
                L(t, "WARN", req, "http", f"http_request method=POST path=/api/orders/{oid}/pay status=402 duration_ms={r.randint(180, 260)} user={user}")
            else:
                L(t, "INFO", req, "orders", f"payment_success order_id={oid} provider=MockPay")
                L(t, "INFO", req, "http", f"http_request method=POST path=/api/orders/{oid}/pay status=200 duration_ms={r.randint(150, 400)} user={user}")
        else:
            if "DISK_FULL" in on:
                L(t, "ERROR", req, "orders", "order_create_failed error=IOException detail=No_space_left_on_device")
                lines.append("java.io.IOException: No space left on device")
                lines.append("\tat java.base/java.io.FileOutputStream.writeBytes(Native Method)")
                L(t, "ERROR", req, "http", f"http_request method=POST path=/api/orders status=500 duration_ms={r.randint(5, 20)} user={user}")
            else:
                L(t, "INFO", req, "http", f"http_request method=POST path=/api/orders status=201 duration_ms={r.randint(20, 80)} user={user}")
    return lines


def write_all(outdir: str) -> dict:
    os.makedirs(outdir, exist_ok=True)
    labels = {}
    for i, (name, (faults, m, d, accept, desc)) in enumerate(SCENARIOS.items()):
        s, e = START + timedelta(minutes=m), START + timedelta(minutes=m + d)
        lines = gen(faults, s, e, seed=100 + i, noisy=(name == "s8_noisy_no_incident"))
        with open(os.path.join(outdir, f"{name}.log"), "w", encoding="utf-8") as fh:
            fh.write("\n".join(lines) + "\n")
        labels[name] = {"start": s.isoformat() if d else None, "end": e.isoformat() if d else None,
                        "faults": faults, "accept": accept, "description": desc}
    with open(os.path.join(outdir, "labels.json"), "w") as fh:
        json.dump(labels, fh, indent=2)
    return labels


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--outdir", default="hard")
    labs = write_all(ap.parse_args().outdir)
    print(f"wrote {len(labs)} scenarios")
