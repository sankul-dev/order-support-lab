# Escalation package to L3 / product team – template

A good escalation lets L3 start immediately, without asking anything back.

```
Ticket / Priority : INC-____ / P_
SLA restore due   : ______        Time already spent in L2: ____

1. PROBLEM IN ONE SENTENCE
   <endpoint/feature> returns <error> for <who> since <time>.

2. IMPACT
   Users / orders affected, business effect, workaround (yes/no).

3. HOW TO REPRODUCE
   Environment (prod/test), user, exact steps, expected vs actual.
   Reproducible: always / sometimes (x out of y) / not reproduced.

4. EVIDENCE
   - Request IDs: ...
   - First / last occurrence: ...
   - Log extract (only the relevant lines, with stack trace):
   - Metrics: error rate / p95 latency before vs during (Grafana screenshot)
   - Data checks (SQL run + result, read-only):

5. WHAT L2 ALREADY CHECKED / TRIED
   - ruled out: network, single user, browser cache, ...
   - restarts/workarounds applied and their effect

6. WHAT WE NEED FROM L3
   e.g. root cause + fix, or a data correction script for orders 9, 10

7. CONTACT
   L2 owner, shift timing, next handover time
```
