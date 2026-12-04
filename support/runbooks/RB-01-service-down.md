# RB-01 – Order service is down

| | |
|---|---|
| **Alert** | `OrderServiceDown` / Grafana "P1 – Order service is DOWN" |
| **Default priority** | P1 |
| **Symptoms** | Web app shows network errors, `/actuator/health` does not answer, Grafana "Backend status" = DOWN |

## 1. Confirm (2 min)
```bash
./scripts/health_check.sh
curl -s http://localhost:8080/actuator/health
```
- Is only the backend down, or also the DB, frontend and Grafana? If everything is down, suspect the host or network and escalate to infrastructure.
- Check the Grafana panel *Backend status* to see **when** it went down.

## 2. Gather facts (5 min)
```bash
docker compose ps                          # is the container running / restarting?
docker compose logs --tail=200 backend     # last lines before it stopped
grep -E "ERROR|Exception|OutOfMemory|Shutting down" logs/order-service.log | tail -20
```
Look for:
- `Connection refused ... 5432` → the database is unreachable (go to step 3b).
- `OutOfMemoryError` → memory problem (restart, then escalate with the log).
- `APPLICATION FAILED TO START` / `Schema-validation` → bad deployment or config change.

## 3. Restore
a. Container stopped or crashed: `docker compose restart backend`, then re-run the health check.
b. DB down: `docker compose ps db` and `docker compose logs db`. Restart the DB only if the runbook owner allows it.
c. Started failing right after a deployment: ask the release owner about a **rollback**. Do not change code.

## 4. Communicate
- Open or update the P1 ticket using `templates/incident-ticket.md`.
- Send a client update within 15 min and then every 30 min, even if there is no news yet.

## 5. Escalate to L3 when
- It is not restored within 30 min, the restart does not help, or the start-up error is in application code or config.
- Use `templates/escalation-to-L3.md` and attach the log lines, timeline and what you already tried.
