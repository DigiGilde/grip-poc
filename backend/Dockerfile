FROM python:3.13-slim AS builder

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

WORKDIR /app

# A patient, less parallel download: the default settings time out on slow
# or filtered networks, and a build that fails halfway is the costly case.
# Copy mode because the cache mount lives on another filesystem.
ENV UV_HTTP_TIMEOUT=120 \
    UV_CONCURRENT_DOWNLOADS=4 \
    UV_LINK_MODE=copy

# Dependencies first, so a code change does not reinstall them.
COPY pyproject.toml uv.lock ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-dev --no-install-project

COPY . .
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-dev


# The Rijkshuisstijl files a document may use: the Rijkslint with the coat of
# arms, and the typeface. They come from the design system package, at the
# version the frontend uses (frontend/package.json; a test keeps the two
# equal). They are in the image so that an organisation that may carry them
# can point LETTERHEAD_LOGO_PATH and DOCUMENT_FONT_DIR here; nothing uses them
# until those settings are set. Their terms are in huisstijl/NOTICES.md: the
# logo and the typeface are for the Rijksoverheid and those working on its
# behalf only.
FROM node:22-slim AS huisstijl
ARG NLDD_DESIGN_SYSTEM_VERSION=0.29.0
WORKDIR /pkg
RUN npm pack "@nldd/design-system@${NLDD_DESIGN_SYSTEM_VERSION}" --silent \
    && tar -xzf nldd-design-system-*.tgz \
    && mkdir -p /huisstijl/fonts \
    && cp package/dist/favicon.svg /huisstijl/rijkslogo.svg \
    && cp package/dist/fonts/RijksSansWeb-Regular.woff2 \
          package/dist/fonts/RijksSansWeb-Italic.woff2 /huisstijl/fonts/ \
    && cp package/NOTICES.md /huisstijl/NOTICES.md


# The RegelRecht rule engine, built from source at the commit pinned in
# regelrecht.toml (a test keeps the two equal). Its Cargo config asks for the
# mold linker on x86_64 Linux, which this image does not have.
FROM rust:1.96.0-slim AS regelrecht
ARG REGELRECHT_COMMIT=d170300010705b2df255ea86f19ba541461e451b
RUN apt-get update \
    && apt-get install -y --no-install-recommends git ca-certificates \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /src
RUN git init -q . \
    && git fetch -q --depth 1 https://github.com/NederlandseDigitaleDienst/regelrecht "$REGELRECHT_COMMIT" \
    && git checkout -q FETCH_HEAD \
    # rm, not trash: a container build has no Trash
    && rm -f packages/.cargo/config.toml
WORKDIR /src/packages
RUN --mount=type=cache,target=/usr/local/cargo/registry \
    --mount=type=cache,target=/src/packages/target \
    cargo build --release --locked -p regelrecht-engine --bin evaluate \
    && cp target/release/evaluate /evaluate


FROM python:3.13-slim

# uv is only needed for the reload setup in docker-compose; the entrypoint
# uses the venv directly.
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

# Text layout for the PDF of a quote (WeasyPrint needs pango), and a
# sans-serif to fall back on when no huisstijl typeface is configured.
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        libpango-1.0-0 libpangoft2-1.0-0 libharfbuzz-subset0 fonts-dejavu-core \
    && rm -rf /var/lib/apt/lists/*

RUN useradd --create-home --uid 1001 appuser

WORKDIR /app

COPY --from=builder --chown=appuser:appuser /app /app
COPY --from=huisstijl --chown=appuser:appuser /huisstijl /app/huisstijl
COPY --from=regelrecht /evaluate /usr/local/bin/regelrecht-evaluate
# The regulations are not part of the build context of the backend: pass them
# as a second one (--build-context regels=./regels).
COPY --from=regels --chown=appuser:appuser . /app/regels

USER 1001

ENV PATH="/app/.venv/bin:$PATH"
# Unbuffered, so log lines and tracebacks reach the container log at once.
ENV PYTHONUNBUFFERED=1
ENV REGELRECHT_EVALUATE=/usr/local/bin/regelrecht-evaluate
ENV REGULATIONS_DIR=/app/regels
# Fontconfig reports an error at every start unless it can write a cache,
# even next to a prebuilt system cache, and HOME is not writable on ZAD.
ENV XDG_CACHE_HOME=/tmp

ARG GIT_SHA=""
ARG BUILD_TIME=""
ENV GIT_SHA=$GIT_SHA
ENV BUILD_TIME=$BUILD_TIME

# 8080: the application. 8090: the federation listener, which must only be
# reachable from the FSC inway.
EXPOSE 8080 8090

# The process is chosen with GRIP_PROCESS or the first argument:
# web (default), federation, worker or all. See entrypoint.sh.
ENTRYPOINT ["sh", "/app/entrypoint.sh"]
