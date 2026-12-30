#!/usr/bin/env bash
# Sends spam, ham and bad requests, then asks Prometheus what it saw.
set -euo pipefail
k() { minikube kubectl -- "$@"; }
k port-forward -n secure-ml svc/api 8000:8000 >/dev/null &
k port-forward -n monitoring svc/prometheus 9090:9090 >/dev/null &
trap 'pkill -f "port-forward.*svc/(api|prometheus)" || true' EXIT
sleep 5
send() { curl -s -o /dev/null localhost:8000/predict -H 'content-type: application/json' -d "$1"; }
for i in $(seq 200); do
  send '{"text":"WINNER! Claim your free prize, call now"}'
  send '{"text":"see you at lunch tomorrow"}'
  if [ $((i % 10)) -eq 0 ]; then send '{"text":""}'; fi
  sleep 0.2
done
sleep 20
for q in 'up{job="api"}' 'sum by (status) (api_requests_total)' 'sum by (label) (api_predictions_total)'; do
  echo "== $q"
  curl -sG localhost:9090/api/v1/query --data-urlencode "query=$q" |
    python3 -c 'import json,sys
for r in json.load(sys.stdin)["data"]["result"]:
    m = r["metric"]; print(" ", m.get("status") or m.get("label") or "api", r["value"][1])'
done
free -h | head -2
