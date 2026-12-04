# RB-03 – Payments failing (HTTP 502)

| | |
|---|---|
| **Signal** | Users see "Payment provider did not respond", `status=502` on `/pay`, `payment_failed ... error=gateway_timeout` in logs |
| **Default priority** | P1 if all payments fail, P2 if only some fail |

## 1. Confirm scope
```bash
grep "payment_failed" logs/order-service.log | tail -20
grep "payment_failed" logs/order-service.log | grep -oE "error=[a-z_]+" | sort | uniq -c
grep "payment_success" logs/order-service.log | tail -3     # are ANY payments still working?
```
- `gateway_timeout` for everyone means the provider is down → our side is a **dependency incident**.
- `CARD_DECLINED` for one customer means a customer-side issue → this is not an incident, reply to the user.

## 2. Check data consistency (read-only)
Run queries **3, 4 and 7** from `sql/validation_queries.sql`:
- orders marked PAID without a successful payment
- successful payments where the order is still PENDING
- failures grouped by error code

## 3. Restore / workaround
- Check the payment provider's status page and open a ticket with them, including timestamps and sample order IDs.
- Failed orders stay in `PAYMENT_FAILED`. Retrying is safe (the app allows paying again), so once the provider recovers, users or L1 can click **Pay** again.
- Post a banner or message to users: "Payments temporarily unavailable, your order is saved."

## 4. After recovery
- List all orders still in `PAYMENT_FAILED` from the incident window and share it with the business so customers can be contacted.
- Raise a **problem record** if this repeats (for example, add retries or a circuit breaker).
