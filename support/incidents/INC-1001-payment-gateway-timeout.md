# INC-1001 – Payments failing with HTTP 502 (lab simulation)

> Practice incident. It was created with the `PAYMENT_GATEWAY` fault switch, and the evidence is in `sample-logs/order-service.log`.

| | |
|---|---|
| **Priority** | P1. No payment succeeded in the window and there was no workaround except waiting |
| **Window** | 2026-11-24 11:45:44 → 11:59:27 (≈ 14 min) |
| **Impact** | 5 payment attempts failed on 4 orders (214, 207, 212, 217). Order 214 was retried and failed again |
| **Runbook** | RB-03 |

## Detection
`status=502` on `POST /api/orders/{id}/pay`. `log_analyzer.py` reported an incident window `11:45:44 -> 11:59:27, 5 errors [/api/orders/{id}/pay x5]`.

## Evidence
```
11:45:44.008 ERROR [05bee14a] orders - payment_failed order_id=214 provider=MockPay error=gateway_timeout timeout_ms=5000
11:45:44.010 ERROR [05bee14a] http   - http_request method=POST path=/api/orders/214/pay status=502 duration_ms=5010
```
- Every failure was `gateway_timeout`, each took about 5,000 ms (exactly the timeout), and there were no `payment_success` lines in the window → the provider was not answering, not a problem in our code.
- Other endpoints stayed healthy (200s, normal latency) → partial outage limited to the payment dependency.

## Actions
| Time | Action |
|---|---|
| 11:46 | Alert seen, ticket opened as P1, scope checked with `grep payment_failed` |
| 11:50 | Client informed: "Payments unavailable, orders are saved, retry is safe" |
| 11:52 | Provider status checked, ticket raised with the provider (timestamps + request IDs) |
| 12:00 | No new failures after 11:59:27. Test payment succeeded → **restored** |
| 12:10 | Read-only SQL (queries 3, 4, 7) → 4 orders left in PAYMENT_FAILED. List shared with the business |

## Root cause / follow-up
External provider outage. Problem record raised to add an automatic retry and a clearer user message.
