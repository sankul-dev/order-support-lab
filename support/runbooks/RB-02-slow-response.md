# RB-02 – Slow responses

| | |
|---|---|
| **Alert** | `SlowApiResponses` (p95 > 2 s for 5 min) |
| **Default priority** | P3 (P2 if users cannot finish their work) |
| **Symptoms** | Order list takes several seconds, spinner keeps turning, browser shows long "Waiting for server response" |

## 1. Confirm and measure
- **Browser DevTools → Network tab**: reload, click the slow call, open **Timing**. A long *Waiting for server response (TTFB)* means the backend is slow, not the browser or the network.
- **Grafana → "p95 latency by endpoint"**: is one endpoint slow or all of them?
```bash
./scripts/log_check.sh logs/order-service.log          # "Slow requests" section
grep "slow_query" logs/order-service.log | tail
```

## 2. Narrow it down
| What you see | Likely cause | Next step |
|---|---|---|
| One endpoint slow, `slow_query ... full_scan_missing_index` | Database query / missing index | Escalate to L3/DBA with the query and timings |
| All endpoints slow, `hikaricp_connections_pending` > 0 | DB connection pool exhausted | See RB-05, check for long-running DB sessions |
| Slow only for one user | Their network, browser, or a big data set | Ask for a HAR file and their location/time |
| Started at a deployment time | New code | Inform the release owner, consider a rollback |

## 3. Workaround
- Use the status filter (`?status=PENDING`) so the list returns fewer rows.
- Tell users which screen is affected and that the data is correct, it is only slow.

## 4. Escalate
Send L3 the endpoint, p95 before and after, the first time it was seen, sample request IDs, and the `slow_query` log lines.
