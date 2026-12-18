# syntax=docker/dockerfile:1
# The daily AQI forecast, as a container that runs itself.
#
# Base: the official Playwright Python image, pinned to the version this project's tests already
# use. It carries Chromium and every system library the browser needs, which is the one part of a
# run that cannot be installed reliably with pip alone. aqi.in answers a plain HTTP request with a
# bot check, so a browser is not optional here.
#
# Build:  docker build -t air-quality-forecast .
# Run:    docker compose up -d --build          (see compose.yaml, and RUNBOOK.md for the env vars)
FROM mcr.microsoft.com/playwright/python:v1.66.0-noble

# The model shells out to curl for Open-Meteo and FIRMS, and the scheduler computes the next run in
# local time, which needs the zone database.
RUN apt-get update \
 && apt-get install -y --no-install-recommends curl ca-certificates tzdata python3-pip \
 && rm -rf /var/lib/apt/lists/*

ENV PYTHONUNBUFFERED=1 \
    TZ=Asia/Kolkata \
    MODE=schedule \
    RUN_TIMES=08:15:daily \
    PUBLISH=0 \
    STATE_DIR=/state \
    HEALTH_PORT=8080 \
    GRACE_MINUTES=90

WORKDIR /app
COPY . /app

# The scripts are executed directly, so the image must not depend on the file modes in the checkout.
RUN chmod +x /app/docker/*.sh

# The base image carries the browsers. Make sure the interpreter this image actually runs can import
# the client at the same version, and let the build fail here if it cannot.
RUN python3 -m pip install --no-cache-dir --break-system-packages "playwright==1.66.0"

# Fail the build, not the first run, if the browser is not usable.
RUN python3 -c "from playwright.sync_api import sync_playwright as s; p=s().start(); b=p.chromium.launch(); b.close(); p.stop(); print('chromium launches')"

# Run state lives here: the last run's outcome, the job logs, the feed backup. A named volume keeps
# it across container restarts, which is what lets the health signal survive a redeploy.
RUN mkdir -p /state && chmod 0777 /state
VOLUME ["/state"]
EXPOSE 8080

# Healthy means today's run happened and succeeded, not that the process is up. The first check is
# generous because a fresh container may catch up a run immediately.
HEALTHCHECK --interval=5m --timeout=15s --start-period=5m --retries=2 \
  CMD ["python3", "docker/health.py"]

ENTRYPOINT ["/app/docker/entrypoint.sh"]
