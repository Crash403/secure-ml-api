#!/usr/bin/env bash
# Gate: any leaked secret; Semgrep ERROR; Trivy HIGH/CRITICAL
# (image findings only when a fix exists; the full list is saved as a report).
set -uo pipefail
cd "$(dirname "$0")/.."
source scripts/scanners.sh
IMG=${1:-secure-ml-api:local}
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
docker save "$IMG" -o "$tmp/image.tar" || exit 1
failed=0

gate() {
  local name=$1 rc; shift
  echo "=== $name"
  "$@"; rc=$?
  if [ "$rc" -eq 0 ]; then echo "PASS $name"; else echo "FAIL $name (exit $rc)"; failed=1; fi
}
trivy_image() {
  docker run --rm -v trivy-cache:/root/.cache -v "$tmp:/in:ro" "$TRIVY_IMAGE" \
    image --input /in/image.tar --severity HIGH,CRITICAL "$@"
}

gate gitleaks run_gitleaks "$PWD" git
gate semgrep run_semgrep "$PWD"
gate trivy-repo run_trivy_fs "$PWD"
gate trivy-image trivy_image --ignore-unfixed --exit-code 1
trivy_image > docs/evidence/trivy-image-full.txt
exit "$failed"
