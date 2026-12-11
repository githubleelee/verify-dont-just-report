# Round-6 sandbox (SPEC_EXPC6): CPython 3.15 with pinned libraries, installed offline from wheels
# downloaded on the host (container DNS is unavailable during builds here; hashes in SHA256SUMS).
# Run-time rules as aplab-sandbox:py312: --network none, read-only root, tmpfs, non-root.
FROM python:3.15-slim@sha256:65a65fc7b30b06cb6df4930fd4650697cb23f4c2698ab81fc87e4b031bc36928
COPY wheels /tmp/wheels
RUN pip install --no-cache-dir --no-index --find-links /tmp/wheels \
        pytest==9.2.0 numpy==2.5.5 pandas==3.1.1 pydantic==2.14.4 more-itertools==11.2.1 click==8.5.1 \
    && rm -rf /tmp/wheels && useradd -m runner
USER runner
WORKDIR /work
