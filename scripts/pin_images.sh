#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
pin() {
  local arg=$1 ref=$2 digest
  digest=$(docker buildx imagetools inspect "$ref" --format '{{.Manifest.Digest}}')
  sed -i "s|^ARG $arg=.*|ARG $arg=$ref@$digest|" Dockerfile
}
pin PYTHON_IMAGE python:3.14-slim-trixie
pin UV_IMAGE ghcr.io/astral-sh/uv:0.13.6
grep '^ARG' Dockerfile
