#!/usr/bin/env bash
# ---------------------------------------------------------------
# Checks that every part of the lab is up.
#   ./scripts/health_check.sh            # check once
#   ./scripts/health_check.sh --watch    # check every 30 seconds
# Exit code 0 = all UP, 1 = something is DOWN (useful for cron / alerts)
# ---------------------------------------------------------------

BACKEND="${BACKEND_URL:-http://localhost:8080}"
FRONTEND="${FRONTEND_URL:-http://localhost:3000}"
GRAFANA="${GRAFANA_URL:-http://localhost:3001}"
PROMETHEUS="${PROMETHEUS_URL:-http://localhost:9090}"

check() {
  local name="$1" url="$2" expect="${3:-200}"
  local start end code ms
  start=$(date +%s%3N)
  code=$(curl -s -o /dev/null -w '%{http_code}' --max-time 5 "$url")
  end=$(date +%s%3N); ms=$((end - start))
  if [[ "$code" == "$expect" ]]; then
    printf '  %-12s UP     (HTTP %s, %s ms)\n' "$name" "$code" "$ms"
    return 0
  else
    printf '  %-12s DOWN   (HTTP %s, %s ms)  %s\n' "$name" "${code:-000}" "$ms" "$url"
    return 1
  fi
}

run_checks() {
  local failed=0
  echo "Health check at $(date '+%Y-%m-%d %H:%M:%S')"
  check "backend"    "$BACKEND/actuator/health"   || failed=1
  check "frontend"   "$FRONTEND/"                 || failed=1
  check "prometheus" "$PROMETHEUS/-/healthy"      || failed=1
  check "grafana"    "$GRAFANA/api/health"        || failed=1

  # database status as reported by the backend itself
  db=$(curl -s --max-time 5 "$BACKEND/actuator/health" | grep -oE '"db":\{"status":"[A-Z]+"' | grep -oE '[A-Z]+"$' | tr -d '"')
  printf '  %-12s %s\n' "database" "${db:-UNKNOWN (backend not reachable)}"
  [[ "$db" == "UP" ]] || failed=1

  if [[ $failed -eq 1 ]]; then echo "RESULT: ATTENTION NEEDED"; else echo "RESULT: ALL UP"; fi
  return $failed
}

if [[ "${1:-}" == "--watch" ]]; then
  while true; do run_checks; echo; sleep 30; done
else
  run_checks
fi
