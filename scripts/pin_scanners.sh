#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
: > scripts/scanners.env
pin() {
  local digest
  digest=$(docker buildx imagetools inspect "$2" --format '{{.Manifest.Digest}}')
  echo "$1=$2@$digest" >> scripts/scanners.env
}
pin SEMGREP_IMAGE semgrep/semgrep:1.189.0
pin TRIVY_IMAGE aquasec/trivy:0.77.0
pin GITLEAKS_IMAGE ghcr.io/gitleaks/gitleaks:v8.30.1
cat scripts/scanners.env
