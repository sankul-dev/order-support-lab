# INC-1004 – HTTP 500 on order details (lab simulation)

> Practice incident created with the `DB_ERROR` fault switch.

| | |
|---|---|
| **Priority** | P2. One key screen failing for several users |
| **Window** | 2026-11-24 15:36:10 → 15:39:07 |
| **Impact** | `GET /api/orders/{id}` returned 500 after about 30 s (2 requests) |
| **Runbook** | RB-05 |

## Investigation
The user quoted request ID `ed3092f5` from the error screen.
```bash
./scripts/log_check.sh sample-logs/order-service.log ed3092f5
```
```
ERROR [ed3092f5] errors - unhandled_exception type=DataAccessResourceFailureException
  message="Could not get JDBC connection: connection pool exhausted (HikariPool-1, active=10, waiting=25)"
	at com.supportlab.orders.web.OrderController.get(OrderController.java:52)
ERROR [ed3092f5] http - http_request method=GET path=/api/orders/76 status=500 duration_ms=30004
```
- `active=10` = the whole pool was in use, and `waiting=25` = requests were queued. The 30-second duration matches the pool's wait timeout.
- Grafana *DB connections active / pending* showed the pool fully used.

## Actions
- Checked DB health and long-running sessions (read-only).
- A backend restart freed the connections as a temporary workaround. Recorded in the ticket.
- Escalated to L3 with the stack trace, request IDs and metrics: find what holds connections, and review the pool size.
