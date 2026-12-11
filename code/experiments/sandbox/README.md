# Sandbox images

- `py315/Dockerfile` -> `aplab-sandbox:py315` (rounds 6-8; also the Claude Code arm's agent and proxy containers):
  CPython 3.15 (`python:3.15-slim`) with pytest 9.2.0, numpy 2.5.5, pandas 3.1.1, pydantic 2.14.4,
  more-itertools 11.2.1 and click 8.5.1, installed offline from wheels. The wheels are not included; download the
  exact files listed in `py315/SHA256SUMS` from PyPI into `py315/wheels/` and check them with
  `cd py315/wheels && sha256sum -c ../SHA256SUMS`, then `docker build -t aplab-sandbox:py315 py315`.
- `Dockerfile` -> `aplab-sandbox:py312` (rounds 4-5): `python:3.12-slim` with pytest 8.3.3, pluggy 1.5.0,
  iniconfig 2.0.0 and packaging 24.1 from `wheels/` (not included; download these four wheels from PyPI).

Run-time rules (`code/experiments/expC4/sandbox.py`, `expC6/sandbox6.py`): `--network none`, read-only root and
read-only `/work` mount, tmpfs, 1 GB memory, 1 CPU, 256 pids, no capabilities, non-root user `runner`.

Images as recorded on the study machine (2026-12-10, `docker image inspect`):

| image | id / digest |
|---|---|
| `python:3.15-slim` (base of py315) | `sha256:65a65fc7b30b06cb6df4930fd4650697cb23f4c2698ab81fc87e4b031bc36928` |
| `aplab-sandbox:py315` (built 2026-11-23) | `sha256:99fa8a81edab863eea39cdbbc799e8e65041b1b7468a74f569deec22cac4d510` |
| `python:3.12-slim` (base of py312) | `sha256:5e2bdb1b0d542d5039cffb8181c65930093949194a65c365dfb1b0fe13a4fa5b` |
| `aplab-sandbox:py312` (built 2026-11-20) | `sha256:a7a26fcf5c142fe2cfce9ff9086d9d3fa2ba7cad80241b39550224f313742519` |

Both Dockerfiles pin their base image to the digests above (`FROM python:3.1x-slim@sha256:...`); these are the
registry index digests (`RepoDigests`), checked to resolve on Docker Hub on 2026-12-11.
