# Problem record / RCA – template

Raised when an incident is serious (P1/P2) or keeps repeating. The goal is a permanent fix, not just a restore.

```
Problem ID      : PRB-____        Linked incidents: INC-____, INC-____
Status          : Open / Root cause known / Fix in progress / Closed

1. WHAT HAPPENED (short timeline, with times)
2. IMPACT (users, duration, orders, SLA breached? y/n)
3. ROOT CAUSE
   Use "5 Whys":
   Why 1: Payments failed            -> provider did not answer within 5 s
   Why 2: Why no answer?             -> provider outage
   Why 3: Why did users see errors?  -> no retry, no fallback message
   ...
4. WHY WE DID NOT CATCH IT EARLIER (monitoring gap?)
5. ACTIONS
   | Action | Type (fix / monitor / process / KB) | Owner | Due |
6. KNOWN ERROR + WORKAROUND (until fixed)
```
