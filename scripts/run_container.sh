#!/usr/bin/env bash
set -euo pipefail
IMG=${1:-secure-ml-api:stage2}
# Record the model hash right after build, then inject it at run time
HASH=$(docker run --rm --network none "$IMG" \
  python -c 'print(open("models/model.sha256").read().strip())')
docker rm -f sml >/dev/null 2>&1 || true
docker run -d --name sml -p 127.0.0.1:8000:8000 -e MODEL_SHA256="$HASH" \
  --read-only --tmpfs /tmp:rw,noexec,nosuid,size=16m \
  --cap-drop ALL --security-opt no-new-privileges \
  --memory 512m --cpus 1 --pids-limit 200 "$IMG" >/dev/null
