# Shared by scan.sh and scan_selftest.sh. Each function scans the directory in $1.
source scripts/scanners.env || exit 1

run_gitleaks() {  # $2 = git (history) or dir (files)
  docker run --rm -v "$1:/src:ro" "$GITLEAKS_IMAGE" "$2" --redact --verbose /src
}
run_semgrep() {
  docker run --rm -v "$1:/src:ro" -w /src \
    -e GIT_CONFIG_COUNT=1 -e GIT_CONFIG_KEY_0=safe.directory -e GIT_CONFIG_VALUE_0=/src \
    "$SEMGREP_IMAGE" semgrep scan --config p/python --config p/dockerfile \
    --severity ERROR --error --metrics=off
}
run_trivy_fs() {
  docker run --rm -v trivy-cache:/root/.cache -v "$1:/src:ro" "$TRIVY_IMAGE" fs \
    --scanners vuln,misconfig --severity HIGH,CRITICAL --exit-code 1 \
    --skip-dirs /src/.venv /src
}
