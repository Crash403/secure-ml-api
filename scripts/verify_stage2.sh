#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
IMG=secure-ml-api:stage2
docker build -t "$IMG" .
bash scripts/run_container.sh "$IMG"
for _ in $(seq 30); do curl -sf localhost:8000/healthz && break; sleep 1; done; echo
curl -s localhost:8000/predict -H 'content-type: application/json' \
  -d '{"text":"WINNER! Claim your free prize, call now"}'; echo
echo "uid=$(docker exec sml id -u)"
docker exec sml touch /app/x 2>&1 || true
docker exec sml sh -c '[ -e /app/data ] && echo "dataset LEAKED" || echo "no dataset"
command -v uv pip || echo "no uv/pip"'
docker inspect sml --format 'readonly={{.HostConfig.ReadonlyRootfs}} capdrop={{.HostConfig.CapDrop}} secopt={{.HostConfig.SecurityOpt}}'
docker run --rm --read-only -e MODEL_SHA256=bad "$IMG" 2>&1 | grep -m1 'hash mismatch' || true
docker images "$IMG" --format 'size={{.Size}}'
docker rm -f sml >/dev/null
