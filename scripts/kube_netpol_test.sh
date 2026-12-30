#!/usr/bin/env bash
# Shows traffic working without the policy, then blocked with it.
set -uo pipefail
cd "$(dirname "$0")/.."
k() { minikube kubectl -- "$@"; }

IN='import time, urllib.request
time.sleep(5)
try:
    print("REACHED", urllib.request.urlopen("http://api.secure-ml.svc:8000/healthz", timeout=5).status)
except Exception as e:
    print("BLOCKED", type(e).__name__)'
OUT='import socket
try:
    socket.create_connection(("1.1.1.1", 443), 5); print("REACHED internet")
except Exception as e:
    print("BLOCKED", type(e).__name__)'

probe() {  # $1 = pod name, $2 = label
  k run "$1" -n clients --image=secure-ml-api:local --image-pull-policy=Never \
    --restart=Never --labels="$2" --rm -i --quiet --command -- python -c "$IN"
}
egress() { k exec -n secure-ml deploy/api -- python -c "$OUT"; }

echo "--- WITHOUT policy"
k delete networkpolicy --all -n secure-ml >/dev/null; sleep 5
echo -n "stranger -> api: "; probe stranger access=none
echo -n "api -> internet: "; egress

echo "--- WITH policy"
k apply -f k8s/networkpolicy.yaml >/dev/null; sleep 5
echo -n "stranger -> api: "; probe stranger access=none
echo -n "allowed  -> api: "; probe allowed access=api
echo -n "api -> internet: "; egress
