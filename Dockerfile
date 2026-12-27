# Digests are filled in by scripts/pin_images.sh
ARG PYTHON_IMAGE=python:3.14-slim-trixie@sha256:6d1ef73b35eb9aa9e2e268517bc82e2e8ec7a74dbac397b46c70b020331084d0
ARG UV_IMAGE=ghcr.io/astral-sh/uv:0.13.6@sha256:af22a52f5eafef3d78e551599d405c02df61919d18028f0cea8eda93bc9986d0

FROM ${UV_IMAGE} AS uv

# ---- build: dependencies, dataset, model ----
FROM ${PYTHON_IMAGE} AS build
COPY --from=uv /uv /usr/local/bin/uv
ENV UV_PYTHON_DOWNLOADS=0 UV_LINK_MODE=copy UV_COMPILE_BYTECODE=1
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-install-project
ADD --checksum=sha256:1587ea43e58e82b14ff1f5425c88e17f8496bfcdb67a583dbff9eefaf9963ce3 \
    https://archive.ics.uci.edu/static/public/228/sms+spam+collection.zip data/sms.zip
COPY app/ app/
RUN python -c 'import zipfile; zipfile.ZipFile("data/sms.zip").extract("SMSSpamCollection","data")' \
 && .venv/bin/python -m app.train

# ---- runtime: no uv, pip, dataset or tests ----
FROM ${PYTHON_IMAGE} AS runtime
RUN python -m pip uninstall -y pip \
 && groupadd --system --gid 10001 app \
 && useradd --system --uid 10001 --gid app --no-create-home --shell /usr/sbin/nologin app
WORKDIR /app
# Files stay root-owned, so the app user can read but not modify them
COPY --from=build /app/.venv .venv
COPY --from=build /app/app app
COPY --from=build /app/models models
ENV PATH="/app/.venv/bin:$PATH" PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 OMP_NUM_THREADS=1
USER 10001:10001
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=3s --start-period=10s \
  CMD ["python","-c","import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/healthz', timeout=2)"]
CMD ["python","-m","uvicorn","app.main:app","--host","0.0.0.0","--port","8000"]
