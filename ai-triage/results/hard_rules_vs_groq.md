| Scenario | Expected | Rules | LLM | 
|---|---|---|---|
| s1_overlap: Two faults at once: payment 502s AND slow order list | PAYMENT_GATEWAY/SLOW_ORDERS | ✅ PAYMENT_GATEWAY (names one) | ✅ PAYMENT_GATEWAY (names one) | 
| s2_slow_rampup: Latency creeps up over 45 min (100 ms to 3.5 s); slow_query warnings only near the end | SLOW_ORDERS | ✅ SLOW_ORDERS | ✅ SLOW_ORDERS | 
| s3_partial_payment: Only ~15% of payments fail with 502 (partial outage) | PAYMENT_GATEWAY | ✅ PAYMENT_GATEWAY | ✅ PAYMENT_GATEWAY | 
| s4_disk_full_new: New fault not in the catalogue: disk full, creating orders returns 500 IOException | UNKNOWN | ❌ DB_ERROR | ✅ UNKNOWN | 
| s5_login_bruteforce: Look-alike: burst of failed logins (401 bad_credentials) - security issue, not session expiry | UNKNOWN | ❌ SHORT_SESSION | ✅ UNKNOWN | 
| s6_card_declines: Look-alike: card declines (402) spike - bank side, gateway is healthy | UNKNOWN | ✅ UNKNOWN | ❌ PAYMENT_GATEWAY | 
| s7_db_pool: DB connection pool exhausted: order details slow (3 s) then 500 SQLTransientConnectionException | DB_ERROR | ✅ DB_ERROR | ✅ DB_ERROR | 
| s8_noisy_no_incident: No incident: lunch traffic burst x3 and rare one-off 500s. Any alert is a false alarm | no alert | ✅ - | ✅ - | 

Rules: 6/8 correct, 0 false alarms.
LLM: 7/8 correct, 0 false alarms.
