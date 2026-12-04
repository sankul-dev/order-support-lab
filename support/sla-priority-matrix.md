# Priority & SLA Matrix

> Example values used in this lab. In a real engagement the numbers come from the client contract (SLA).

## How to pick the priority

Priority = **Impact** (how many users / how much business) × **Urgency** (is there a workaround, is it getting worse).

| | Many users / core business stopped | Some users / one feature | One user / cosmetic |
|---|---|---|---|
| **No workaround** | **P1** | **P2** | **P3** |
| **Workaround exists** | **P2** | **P3** | **P4** |

## Targets

| Priority | Example | First response | Updates to client | Restore / workaround | Escalate to L3 if not restored in |
|---|---|---|---|---|---|
| **P1 – Critical** | App down, nobody can pay or log in | 15 min | every 30 min | 4 h | 30 min |
| **P2 – High** | One key feature broken for many users (500 errors on order details) | 30 min | every 1 h | 8 h | 2 h |
| **P3 – Medium** | Slow pages, one user affected, workaround available | 4 business h | daily | 3 business days | 1 business day |
| **P4 – Low** | Cosmetic issue, question, small change request | 1 business day | on change | next release | – |

## Important terms
- **Response time** – time until someone in support acknowledges the ticket and starts working on it.
- **Resolution / restore time** – time until the service works again for the user (a workaround counts). The permanent fix can come later through **problem management**.
- **SLA clock** – usually paused while we wait for information from the user ("pending customer").
- **SLA breach** – target missed. Escalate *before* the breach, never after it.
- **Incident vs Problem** – an *incident* is one interruption that needs to be restored quickly. A *problem* is the underlying root cause behind one or more incidents, and it gets a permanent fix (RCA).
