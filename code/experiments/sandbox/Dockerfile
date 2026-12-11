# Sandbox for running real-bug task repositories and agent-written code.
# Network is disabled at run time (--network none); only pytest is installed,
# from wheels downloaded on the host (container DNS is unavailable during builds here).
FROM python:3.12-slim@sha256:5e2bdb1b0d542d5039cffb8181c65930093949194a65c365dfb1b0fe13a4fa5b
COPY wheels /tmp/wheels
RUN pip install --no-cache-dir --no-index --find-links /tmp/wheels pytest==8.3.3 \
    && rm -rf /tmp/wheels && useradd -m runner
USER runner
WORKDIR /work
