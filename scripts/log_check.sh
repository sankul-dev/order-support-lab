#!/usr/bin/env bash
# ---------------------------------------------------------------
# Quick log triage for the order service.
#
#   ./scripts/log_check.sh                                   # uses ./logs/order-service.log
#   ./scripts/log_check.sh sample-logs/order-service.log     # any log file
#   ./scripts/log_check.sh sample-logs/order-service.log ed3092f5   # follow ONE request
#   ./scripts/log_check.sh sample-logs/order-service.log "" "15:3"  # only lines from 15:30-15:39
# ---------------------------------------------------------------
set -euo pipefail

LOG="${1:-logs/order-service.log}"
REQ_ID="${2:-}"
TIME_FILTER="${3:-}"

if [[ ! -f "$LOG" ]]; then
  echo "Log file not found: $LOG" >&2
  exit 1
fi

# optional time window, e.g. "15:3" keeps 15:30:00-15:39:59
if [[ -n "$TIME_FILTER" ]]; then
  TMP=$(mktemp)
  grep " $TIME_FILTER" "$LOG" > "$TMP" || true
  LOG="$TMP"
fi

line() { printf '%*s\n' 60 '' | tr ' ' '-'; }

# --- follow one request ID end to end ---
if [[ -n "$REQ_ID" ]]; then
  echo "All log lines for request $REQ_ID:"
  line
  # print the request's lines plus any stack-trace lines that belong to them
  awk -v id="[$REQ_ID]" '
    /^[0-9]{4}-[0-9]{2}-[0-9]{2} / { keep = index($0, id) > 0 }
    keep { print; found = 1 }
    END { if (!found) print "No lines found for " id }
  ' "$LOG"
  exit 0
fi

echo "Log file : $LOG"
echo "Period   : $(head -1 "$LOG" | cut -c1-19)  ->  $(grep -E '^[0-9]{4}-' "$LOG" | tail -1 | cut -c1-19)"
line
echo "Lines by level:"
grep -oE '^[0-9-]+ [0-9:.]+ (INFO|WARN|ERROR)' "$LOG" | awk '{print $3}' | sort | uniq -c | sort -rn
line
echo "HTTP status codes (API requests):"
grep -oE 'status=[0-9]{3}' "$LOG" | sort | uniq -c | sort -rn
line
echo "Top error types:"
grep -E ' ERROR | WARN ' "$LOG" | grep -oE '(api_error code=[A-Z_]+|auth_failed reason=[a-z_]+|payment_failed .*error=[a-z_]+|unhandled_exception type=[A-Za-z]+|slow_query table=[a-z]+)' \
  | sed -E 's/payment_failed order_id=[0-9]+ provider=([A-Za-z]+) error=/payment_failed provider=\1 error=/' \
  | sort | uniq -c | sort -rn | head -10
line
echo "5xx errors by endpoint (IDs replaced with {id}):"
grep -E 'status=5[0-9]{2}' "$LOG" | grep -oE 'method=[A-Z]+ path=[^ ]+ status=[0-9]+' \
  | sed -E 's#/[0-9]+#/{id}#g' | sort | uniq -c | sort -rn || echo "none"
line
echo "Slow requests (> 2000 ms), worst 5:"
grep -E 'duration_ms=[0-9]+' "$LOG" | awk -F'duration_ms=' '{split($2,a," "); if (a[1]+0 > 2000) print a[1]" ms  "$0}' \
  | sort -rn | head -5 | cut -c1-160 || true
line
echo "First and last ERROR (incident window):"
grep ' ERROR ' "$LOG" | head -1 | cut -c1-160
grep ' ERROR ' "$LOG" | tail -1 | cut -c1-160
