# RB-04 – Login and session problems

| | |
|---|---|
| **Signal** | "Your session expired" shortly after login, repeated 401 responses, user logged out again and again |
| **Default priority** | P3 (one user) / P2 (many users cannot log in) |

## 1. Ask the user (L1 can collect this)
- Username, time it happened, browser, and the **Request ID** shown on screen.
- Does it happen in a private or incognito window too?

## 2. Check in the browser (screen share or HAR file)
- **DevTools → Network**: find the failing call. Check the status (401) and the response body `reason` (`token_expired`, `unknown_token` or `missing_token`).
- **Request headers**: is `Authorization: Bearer ...` being sent at all?
- **Application tab → Local Storage**: is a `token` saved? Was it cleared?
- **Console**: `[api] ... -> 401` lines show which call failed first.

## 3. Check the logs
```bash
grep "auth_failed" logs/order-service.log | grep "user=priya" | tail
grep -c "reason=token_expired" logs/order-service.log
```
| reason | Meaning | Action |
|---|---|---|
| `bad_credentials` | Wrong password | User side, guide a password reset |
| `missing_token` | Browser did not send the token | Browser extension, storage blocked, or frontend bug → collect HAR |
| `unknown_token` | Backend restarted (sessions are in memory) or the user logged out elsewhere | Log in again, check whether the backend restarted |
| `token_expired` soon after login | Session time is wrong or the server clock is wrong | Compare `expired_at` with the login time, check config, escalate |

## 4. Workaround and escalation
- Workaround: log in again. Avoid long idle periods until it is fixed.
- If many users are affected, or tokens expire within minutes, escalate to L3 with the timeline, user list and log lines.
