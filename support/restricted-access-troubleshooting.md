# Troubleshooting with restricted access

Many managed-service contracts (especially with European clients, because of GDPR) give L2 **no database access, no source code and only filtered logs**. This guide shows how to work under those limits, using the tools in this lab.

| I want to know… | Without DB / code access, use… |
|---|---|
| What exactly failed for this user? | The **request ID** from the error screen → `log_check.sh <log> <requestId>` |
| Is it the browser, the network or the server? | DevTools **Network → Timing** (long "waiting" = server), **Console** errors, the HTTP status code |
| Is it one user or everyone? | Grafana error rate and status panels, `log_analyzer.py` incident windows, grep by `user=` |
| When did it start? | First occurrence in the logs (`grep ... \| head -1`), the Grafana time series, deployment/change calendar |
| Is the data wrong? | API responses (`GET /api/orders/{id}`, `/payments`) instead of SQL, or ask L3/DBA to run a prepared read-only query |
| Where in the code did it break? | Exception type + first `at com.company...` line in the stack trace. Pass it to L3, no need to read the code |
| Is it fixed? | Re-run the reproduction steps, watch error rate and p95 go back to baseline |

## Habits that matter
- Always ask L1 / users for: **time (with time zone), user, screen, request ID, screenshot or HAR file**.
- Write evidence into the ticket as you go. Restricted environments make it costly to collect the same evidence twice.
- Never ask for personal data (names, emails) to be pasted in chat. Use IDs. **GDPR** applies to EU clients.
- Escalate with a complete package (see `templates/escalation-to-L3.md`). L3 should not have to ask you anything back.
