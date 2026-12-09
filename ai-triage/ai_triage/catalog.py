"""Known fault classes of the lab, mapped to runbooks and priorities.

Runbook IDs RB-02..RB-05 and the PAYMENT_GATEWAY=P2 alert come from the lab
README. GUESS: the other priorities and RB-01 were not in the uploaded files;
check support/sla-priority-matrix.md and support/runbooks/ and correct them.
"""
CATEGORIES = {
    "SLOW_ORDERS":     {"runbook": "RB-02", "priority": "P3",  # GUESS
                        "summary": "Order list is slow (slow_query, high p95 latency)"},
    "PAYMENT_GATEWAY": {"runbook": "RB-03", "priority": "P2",
                        "summary": "Payment provider failing, /pay returns 502"},
    "SHORT_SESSION":   {"runbook": "RB-04", "priority": "P3",  # GUESS
                        "summary": "Users logged out early, 401 token_expired"},
    "DB_ERROR":        {"runbook": "RB-05", "priority": "P2",  # GUESS
                        "summary": "Order details return 500 with a stack trace"},
    "UNKNOWN":         {"runbook": "RB-01", "priority": "P3",  # GUESS: RB-01 name unknown
                        "summary": "Does not match a known fault; investigate manually"},
}
