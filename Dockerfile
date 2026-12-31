# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN-MIF-CORE — one-command demo image.
#
# Builds the pure-Python floor (the multi-backend dispatch falls back to Python
# when the Rust extension is absent, so the demo runs with no Rust toolchain) plus
# the `demo` extra for the campaign figures. Build and run the full demo:
#
#   docker build -t scpn-mif-core .
#   docker run --rm scpn-mif-core
#
# It prints the lifecycle + merge-trigger results and writes the campaign JSON +
# PNG artifacts into campaigns/results/ inside the container.

# python:3.14-slim, pinned to its multi-architecture index digest
# (resolved 2026-12-24); Dependabot's docker ecosystem proposes digest updates.
FROM python:3.15-slim@sha256:0f67aa500f18586fe4e9bb124c4431661e28e5254fddab76027fc8b8fc751b8a

RUN apt-get update \
    && apt-get install -y --no-install-recommends make=4.4.1-2 \
    && rm -rf /var/lib/apt/lists/*

# The demo needs no privilege: it runs as an unprivileged user that owns only
# the application directory (the campaign writes its results there).
RUN useradd --create-home --uid 10001 --shell /usr/sbin/nologin mif
WORKDIR /app
COPY --chown=mif:mif . .

RUN pip install --no-cache-dir --require-hashes -r requirements/demo.txt \
    && pip install --no-cache-dir --no-deps .

USER 10001
CMD ["make", "demo"]
