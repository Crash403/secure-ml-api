#!/usr/bin/env bash
# Negative controls: each scanner must catch a planted problem (exit 1).
set -uo pipefail
cd "$(dirname "$0")/.."
source scripts/scanners.sh
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
mkdir "$tmp"/{secret,sast,dep}

# Fake token generated at run time, so it is never committed
printf 'token = "ghp_%s"\n' "$(tr -dc 'A-Za-z0-9' </dev/urandom | head -c 36)" > "$tmp/secret/config.py"
printf 'import subprocess, sys\nsubprocess.call(sys.argv[1], shell=True)\n' > "$tmp/sast/bad.py"
echo 'PyYAML==5.3' > "$tmp/dep/requirements.txt"
failed=0

expect_block() {
  local name=$1 rc; shift
  "$@" > "$tmp/$name.log" 2>&1; rc=$?
  if [ "$rc" -eq 1 ]; then echo "BLOCKED $name"
  else echo "MISSED $name (exit $rc)"; tail -n 20 "$tmp/$name.log"; failed=1; fi
}

expect_block gitleaks run_gitleaks "$tmp/secret" dir
expect_block semgrep run_semgrep "$tmp/sast"
expect_block trivy run_trivy_fs "$tmp/dep"
exit "$failed"
