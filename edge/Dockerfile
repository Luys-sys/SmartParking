FROM python:3.12-slim-bookworm@sha256:44cf1793efa7c7a476bb0f2cff81443f4a072c90c1cb127e2924933daa3e8c64 AS runtime
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 \
    PARKING_CONFIG=/app/config/demo.json \
    PARKING_MODEL=/assets/yolox-s.onnx \
    PARKING_OUTPUT=/output
WORKDIR /app
COPY requirements.txt .
RUN --mount=type=secret,id=pip_ca,target=/run/secrets/pip-ca.pem \
    if [ -f /run/secrets/pip-ca.pem ]; then export PIP_CERT=/run/secrets/pip-ca.pem; fi; \
    pip install --no-cache-dir -r requirements.txt
COPY parking_edge/ parking_edge/
COPY config/ config/
RUN chmod -R a+rX /app && mkdir /output && chown 1000:1000 /output
USER 1000:1000
HEALTHCHECK --interval=10s --timeout=4s --start-period=45s --retries=3 \
    CMD ["python", "-m", "parking_edge", "--healthcheck"]
ENTRYPOINT ["python", "-m", "parking_edge"]

FROM runtime AS cron
USER root
ARG TARGETARCH
RUN --mount=type=bind,source=install-supercronic.py,target=/install-supercronic.py \
    --mount=type=secret,id=pip_ca,target=/run/secrets/pip-ca.pem \
    python /install-supercronic.py "$TARGETARCH"
ENV PARKING_SCHEDULER=cron
USER 1000:1000

# Keep the dependency-free publication schedule as the default image target.
FROM runtime AS monotonic
