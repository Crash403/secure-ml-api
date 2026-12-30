#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
k() { minikube kubectl -- "$@"; }
for img in prom/prometheus:v3.17.0 grafana/grafana:13.4.1; do
  grep -q "image: $img@" monitoring/monitoring.yaml && continue
  digest=$(docker buildx imagetools inspect "$img" --format '{{.Manifest.Digest}}')
  sed -i "s|image: $img\$|image: $img@$digest|" monitoring/monitoring.yaml
done
bash scripts/kube_up.sh
k create namespace monitoring --dry-run=client -o yaml | k apply -f -
k get secret grafana -n monitoring >/dev/null 2>&1 ||
  k create secret generic grafana -n monitoring --from-literal=password="$(openssl rand -hex 12)"
k apply -f monitoring/monitoring.yaml
k rollout status deployment/prometheus -n monitoring --timeout=300s
k rollout status deployment/grafana -n monitoring --timeout=300s
