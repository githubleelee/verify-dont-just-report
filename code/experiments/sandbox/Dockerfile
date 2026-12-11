# Sandbox for running real-bug task repositories and agent-written code.
# Network is disabled at run time (--network none); only pytest is installed,
# from wheels downloaded on the host (container DNS is unavailable during builds here).
FROM python:3.12-slim
COPY wheels /tmp/wheels
RUN pip install --no-cache-dir --no-index --find-links /tmp/wheels pytest==8.3.3 \
    && rm -rf /tmp/wheels && useradd -m runner
USER runner
WORKDIR /work
