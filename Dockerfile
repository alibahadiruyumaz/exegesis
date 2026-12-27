# Production image of the API and the CLI (acceptance 45-47).
# The bge-m3 files and the law texts are not in the image: they are mounted at run time.
# Tags and digests are pinned; check with: docker buildx imagetools inspect <image>:<tag>
# Update the two python lines together: .venv points at the interpreter of its own stage.

FROM python:3.12.16-slim-trixie@sha256:df5f432ededef71dda688441d1e57f631b2427541ac6cce5cf65da41745d3f76 AS builder

# This uv must satisfy build-system.requires in pyproject.toml. Then it builds the project with
# its bundled uv_build; otherwise it downloads an uv_build that uv.lock does not pin.
COPY --from=ghcr.io/astral-sh/uv:0.13.12@sha256:9a080616fc96583cc7014041433121eec66b0e00d255a25b4d9ba81397716fbb /uv /bin/uv

# Use the image's Python. Compile now: the runtime user cannot write .pyc files.
ENV UV_PYTHON_DOWNLOADS=never \
    UV_COMPILE_BYTECODE=1

WORKDIR /app

# Dependencies first: a change in src/ does not reinstall them.
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --group embedding --no-install-project

COPY README.md ./
COPY src ./src
RUN uv sync --locked --no-dev --group embedding --no-editable


FROM python:3.12.16-slim-trixie@sha256:df5f432ededef71dda688441d1e57f631b2427541ac6cce5cf65da41745d3f76

RUN groupadd --gid 10001 appuser \
    && useradd --uid 10001 --gid 10001 --no-create-home --shell /usr/sbin/nologin appuser

# hf writes here when the model service downloads. A new volume takes the owner of the folder it
# is mounted on, so the download runs without root.
RUN install -d -o appuser -g appuser /models /models/hub /models/hub/models--BAAI--bge-m3

WORKDIR /app

# Owned by root: the running process cannot change its own code.
COPY --from=builder /app/.venv /app/.venv

# The model cache is mounted at /models/hub. 0.0.0.0 is the container's own interface;
# what is reachable from outside is decided by the published port.
ENV PATH="/app/.venv/bin:$PATH" \
    HF_HOME=/models \
    HF_HUB_OFFLINE=1 \
    OMP_NUM_THREADS=4 \
    EXEGESIS_API_HOST=0.0.0.0

USER appuser

EXPOSE 8000

CMD ["python", "-m", "exegesis.api.main"]
