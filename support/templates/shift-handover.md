# Shift handover – template

Used at every shift change (3 shifts). The next shift should not need to ask the previous one anything.

```
Date / Shift      : 2026-__-__  |  Morning / Evening / Night
Handed over by    :               Taken over by:

1. SYSTEM HEALTH AT HANDOVER
   Backend / DB / Frontend / Monitoring : UP / DOWN / DEGRADED
   Active alerts in Grafana             :
   Error rate / p95 latency now         :

2. OPEN INCIDENTS (highest priority first)
   | Ticket | P | Summary | Current status | Next action | Owner | SLA due |
   |--------|---|---------|----------------|-------------|-------|---------|

3. WAITING ON OTHERS
   - L3 / product partner: INC-___ – expected answer by ___
   - Customer: INC-___ – waiting for HAR file / screenshot

4. SLA RISKS
   - INC-___ breaches at hh:mm unless ___

5. CHANGES / DEPLOYMENTS IN THIS SHIFT OR NEXT
   -

6. THINGS TO WATCH
   - e.g. payments recovered at 12:00, watch the error rate for 1 h

7. KNOWLEDGE-BASE UPDATES MADE
   - e.g. RB-03 updated with the provider status page link
```

## Example (from the lab incidents on 2026-11-24)

```
Shift: Morning -> Evening, 2026-11-24 13:00 CET
1. Health: all UP. No active alerts. 5xx 0%, p95 0.4 s.
2. Open:
   | INC-1001 | P1 | Payments failing (MockPay timeout) | RESTORED 11:59, monitoring | Confirm with provider RCA | L2 Sankul | RCA due 26-11 |
   | INC-1002 | P3 | Order list slow (3.5 s)            | Workaround given, L3 adding index | Verify after L3 deploy | L2 evening | 27-11 |
3. Waiting: MockPay RCA for INC-1001. L3 index change for INC-1002 (planned 18:00).
4. SLA risks: none.
5. Changes: DB index on orders(status, created_at) at 18:00 – check p95 afterwards.
6. Watch: payment_failed count, and 5 orders in PAYMENT_FAILED from 11:45-11:59 that the business must contact.
7. KB: RB-03 updated with retry guidance.
```
