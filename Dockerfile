# Stage 11's harness and tests in a container: Stage 9 pinned, its locked environment, this repo on top.
# Simulated engagement, synthetic data. No key is baked in: live runs read them from the environment at run time.
#
#   docker build -t stage11-draft-serving .
#   docker run --rm stage11-draft-serving                       # the test suite (no network calls, no spend)
#   docker run --rm stage11-draft-serving python -I scripts/check_no_sealed.py .   # the public snapshot's guard
#
# Tags are pinned, not digests; CI builds this image on every push (.github/workflows/docker.yml).
FROM ghcr.io/astral-sh/uv:0.13.5 AS uv

FROM python:3.12-slim-bookworm

ARG STAGE9_REPO=https://github.com/vamsialladev/loyalty-support-modernization.git
ARG STAGE9_COMMIT=97f6b1fc3a973bbe3add90bc29b6a6df9206c4cc

COPY --from=uv /uv /uvx /bin/
RUN apt-get update \
    && apt-get install -y --no-install-recommends git ca-certificates \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --create-home --uid 10001 app \
    && mkdir /app && chown app:app /app

WORKDIR /app
USER app

# Stage 9 at the reviewed commit (D-001), with its own lock file: the same environment CI and the runs use.
RUN git clone --quiet --no-checkout "$STAGE9_REPO" vendor/stage9 \
    && git -C vendor/stage9 checkout --quiet "$STAGE9_COMMIT" \
    && cd vendor/stage9 \
    && UV_PROJECT_ENVIRONMENT=.venv uv sync --frozen --no-default-groups --group data --group api --group dev

COPY --chown=app:app . .

# The driver records the commit a run came from; the image carries a fresh one-commit repo for that.
RUN git init -q -b main \
    && git -c user.name=image -c user.email=image@localhost add -A \
    && git -c user.name=image -c user.email=image@localhost commit -q -m "image build"

ENV PATH="/app/vendor/stage9/.venv/bin:${PATH}" \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

CMD ["python", "-m", "pytest", "-p", "no:cacheprovider", "-q"]
