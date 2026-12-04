# RB-05 – HTTP 500 errors

| | |
|---|---|
| **Alert** | `HighServerErrorRate` (> 5% of API calls are 5xx) |
| **Default priority** | P2 (P1 if the whole app is unusable) |
| **Symptoms** | "Something went wrong. Please contact support with the request ID." |

## 1. Start from the request ID
The error screen and the JSON response always contain a `requestId`.
```bash
./scripts/log_check.sh logs/order-service.log <requestId>
```
This shows the full story of that one request, including the stack trace.

## 2. How to read the stack trace
- The **first line** gives the exception type and message, which is the most important part.
- The first `at com.supportlab...` line shows **where in our code** it happened. Pass this to L3; you don't need to read the code.
- Common types:
  - `DataAccessResourceFailureException` / `connection pool exhausted` → the database is slow or overloaded, or the connection pool is too small.
  - `NullPointerException` → a code bug, often triggered by unexpected data. Find which record caused it.
  - `ConstraintViolation` / `DataIntegrityViolation` → bad data or a duplicate.

## 3. Scope it
```bash
./scripts/log_check.sh logs/order-service.log     # "5xx errors by endpoint"
python scripts/log_analyzer.py logs/order-service.log   # "Incident windows"
```
- One endpoint or all? One user or all users? Since when? Has it stopped by itself?
- In Grafana, check *Errors by HTTP status* and *DB connections active / pending*.

## 4. Restore and escalate
- Pool exhausted: check the DB (RB-02). A backend restart frees connections as a **temporary** workaround. Record it in the ticket.
- A code error for specific data: find the record (read-only SQL), give users a workaround, and escalate to L3 with the escalation template.
