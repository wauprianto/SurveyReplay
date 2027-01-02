# Draft local-only container. The manifest-list digest was independently
# verified against Docker's official library/python registry on 2027-01-02.
# Trixie candidate: vendor-confirmed fixes for prior Bookworm findings.
# Still requires native full-image scans with a fresh DB; not publication-ready.
FROM docker.io/library/python:3.12-slim-trixie@sha256:df5f432ededef71dda688441d1e57f631b2427541ac6cce5cf65da41745d3f76 AS base
ARG SOURCE_DATE_EPOCH=315532800
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PIP_DISABLE_PIP_VERSION_CHECK=1 PIP_NO_CACHE_DIR=1 PIP_NO_COMPILE=1
LABEL org.opencontainers.image.source="https://github.com/wauprianto/SurveyReplay" \
      org.opencontainers.image.licenses="MIT"

# The builder receives only tracked package files via build.sh. Downloads use
# exact, hashed wheels; no project or private data is copied into the image.
FROM base AS wheel
WORKDIR /source
COPY packaging/docker/build.lock /locks/build.lock
RUN python -m venv /build-env && \
    /build-env/bin/python -m pip install --force-reinstall --only-binary=:all: --require-hashes --index-url=https://pypi.org/simple -r /locks/build.lock
COPY pyproject.toml README.md LICENSE ./
COPY src/surveyreplay src/surveyreplay
RUN /build-env/bin/python -m pip wheel --no-build-isolation --no-deps --no-index --wheel-dir=/wheels .

FROM base AS core-deps
# Validate installation and dependency consistency before removing the
# installer and all its vendored packages from the copied final core venv.
COPY packaging/docker/core.lock /locks/core.lock
COPY --from=wheel /wheels /wheels
RUN python -m venv /opt/surveyreplay && \
    /opt/surveyreplay/bin/python -m pip install --force-reinstall --only-binary=:all: --require-hashes --index-url=https://pypi.org/simple -r /locks/core.lock && \
    /opt/surveyreplay/bin/python -m pip install --no-index --no-deps /wheels/*.whl && \
    /opt/surveyreplay/bin/python -m pip check && \
    /opt/surveyreplay/bin/surveyreplay demo --format json > /tmp/demo.json && \
    /opt/surveyreplay/bin/python -c 'import json; r=json.load(open("/tmp/demo.json")); assert r["synthetic"] and r["result"]["before"]["estimate"] == 45 and r["result"]["after"]["estimate"] == 50' && rm -f /tmp/demo.json && \
    /opt/surveyreplay/bin/python -m pip uninstall --yes pip && \
    /opt/surveyreplay/bin/python -c 'import importlib.util; assert importlib.util.find_spec("pip") is None'

FROM base AS studio-deps
# GHSA-rr9w-vmjp-9cg9: Pillow 13.0.0 remains an open advisory in
# optional PDF/Studio. Deliberate local synthetic QA only, not a fix or waiver
# for newly discovered findings. Do not select this stage by default.
ARG ACCEPT_SCOPED_PILLOW_ADVISORY=""
RUN test "$ACCEPT_SCOPED_PILLOW_ADVISORY" = "GHSA-rr9w-vmjp-9cg9"
COPY packaging/docker/core.lock packaging/docker/studio-extra.lock /locks/
COPY --from=wheel /wheels /wheels
RUN python -m venv /opt/surveyreplay && \
    /opt/surveyreplay/bin/python -m pip install --force-reinstall --only-binary=:all: --require-hashes --index-url=https://pypi.org/simple -r /locks/core.lock -r /locks/studio-extra.lock && \
    /opt/surveyreplay/bin/python -m pip install --no-index --no-deps /wheels/*.whl && \
    /opt/surveyreplay/bin/python -m pip check && \
    /opt/surveyreplay/bin/python -c 'from surveyreplay.studio import app; import reportlab' && \
    /opt/surveyreplay/bin/surveyreplay demo --format pdf -o /tmp/demo.pdf && \
    test -s /tmp/demo.pdf && rm -f /tmp/demo.pdf

FROM base AS runtime
# Builder/venv creation is complete in other stages. Remove the redundant,
# older global pip distribution only from this final runtime filesystem.
# The core venv installer is removed after its actual build-stage pip check.
# This does not erase lower layers or claim that ensurepip/OS advisories vanish.
RUN python -m pip uninstall --yes pip && \
    python -c 'import importlib.util; assert importlib.util.find_spec("pip") is None' && \
    groupadd --gid 10001 surveyreplay && useradd --uid 10001 --gid 10001 --no-create-home --shell /usr/sbin/nologin surveyreplay && \
    mkdir -p /work /output && chown 10001:10001 /work /output
ENV HOME=/tmp PATH=/opt/surveyreplay/bin:$PATH
WORKDIR /work
USER 10001:10001
ENTRYPOINT ["/opt/surveyreplay/bin/surveyreplay"]

# Studio is loopback-only by design. No EXPOSE, published ports or proxy.
FROM runtime AS studio
COPY --from=studio-deps /opt/surveyreplay /opt/surveyreplay
CMD ["studio"]

# The last / default target is the smaller offline core.
FROM runtime AS core
COPY --from=core-deps /opt/surveyreplay /opt/surveyreplay
CMD ["demo"]
