# INC-1002 – Order list very slow (lab simulation)

> Practice incident created with the `SLOW_ORDERS` fault switch.

| | |
|---|---|
| **Priority** | P3. Slow but working, and a workaround existed (status filter) |
| **Window** | 2026-11-24 10:12:16 → 10:48:37 |
| **Impact** | `GET /api/orders` took about 3.5 s instead of about 30 ms. p95 for the endpoint was 3,527 ms |
| **Runbook** | RB-02 |

## Investigation
1. DevTools Network → the `orders` call showed a long *Waiting for server response*, so the browser and network were fine.
2. Logs: 23 lines of `slow_query table=orders note=full_scan_missing_index`, always on the same endpoint.
3. Other endpoints (`/api/orders/{id}`, `POST /api/orders`) were normal → not a general DB or host problem.

## Actions
- Workaround communicated: use the status filter to load fewer rows.
- Escalated to L3/DBA with the endpoint, timings, first-seen time and sample request IDs.
- L3 fix (simulated): add an index. After the change, p95 went back to under 100 ms.
