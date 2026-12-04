# INC-1003 – User logged out repeatedly (lab simulation)

> Practice incident created with the `SHORT_SESSION` fault switch.

| | |
|---|---|
| **Priority** | P3. One user affected, workaround = log in again |
| **Window** | 2026-11-24 14:22:39 → 14:53:00 |
| **Impact** | User `priya` got 17 × HTTP 401 `token_expired` in about 30 min |
| **Runbook** | RB-04 |

## Investigation
- DevTools: the failing call returned `401` with `"reason":"token_expired"`, and the `Authorization` header was present → the token was sent but rejected as expired.
- Logs: `auth_failed reason=token_expired user=priya expired_at=...`. The `expired_at` value was only seconds after the previous `login_success`. The normal session is 30 minutes.
- Only one user was affected and nothing in the logs pointed to the network.

## Outcome
Session timeout configuration (30 s instead of 30 min) identified as the cause and passed to L3 for a config correction. KB article added: "Logged out within a minute → check `expired_at` vs login time".
