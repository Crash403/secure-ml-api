#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
k() { minikube kubectl -- "$@"; }
IMG=secure-ml-api:local
docker build -t "$IMG" .
k apply -f k8s/namespace.yaml
k create namespace clients --dry-run=client -o yaml | k apply -f -
k delete deployment api -n secure-ml --ignore-not-found
minikube image load "$IMG"
HASH=$(docker run --rm --network none "$IMG" \
  python -c 'print(open("models/model.sha256").read().strip())')
k create configmap model-hash -n secure-ml --from-literal=MODEL_SHA256="$HASH" \
  --dry-run=client -o yaml | k apply -f -
k apply -f k8s/deployment.yaml -f k8s/service.yaml -f k8s/networkpolicy.yaml
k rollout status deployment/api -n secure-ml --timeout=180s
k get pods -n secure-ml
