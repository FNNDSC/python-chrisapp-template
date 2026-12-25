# The base image decides what programs the plugin can call. Start from the
# image that already carries the hard-to-install part (a CUDA runtime, FreeSurfer,
# a conda environment) and add Python to it, or start here and add packages below.
# See docs/how-to.adoc, "Add a program that is not Python".
FROM docker.io/python:3.14-slim

LABEL org.opencontainers.image.authors="FNNDSC <dev@babyMRI.org>" \
      org.opencontainers.image.title="Count a word in text files" \
      org.opencontainers.image.description="A ChRIS plugin that counts occurrences of a word in every text file of its input" \
      org.opencontainers.image.source="https://github.com/FNNDSC/pl-plname"

ENV LANG=C.UTF-8 LC_ALL=C.UTF-8 PYTHONUNBUFFERED=1

# Programs the plugin runs that pip cannot install go here, one RUN, e.g.
# RUN apt-get update \
#     && apt-get install -y --no-install-recommends dcm2niix \
#     && rm -rf /var/lib/apt/lists/*

# Install the plugin, then leave and remove the source. The container must run
# the installed package and never a copy of the checkout: a subpackage or data
# file that pyproject.toml forgot is then missing here too, and the tests that
# CI runs inside this image catch it before the image is published.
#
# Dependencies are installed at the versions uv.lock records, so the image holds
# what was tested. uv is needed only to read the lock and is removed again.
ARG SRCDIR=/usr/local/src/pl-plname
COPY . ${SRCDIR}
RUN pip install --no-cache-dir uv \
    && cd ${SRCDIR} \
    && uv export --no-cache --locked --no-emit-project --no-hashes -o /tmp/locked.txt \
    && pip install --no-cache-dir -r /tmp/locked.txt \
    && pip install --no-cache-dir --no-deps . \
    && pip uninstall --yes uv \
    && cd / && rm -rf ${SRCDIR} /tmp/locked.txt

WORKDIR /
# No USER line, on purpose: ChRIS chooses the user when it starts the container,
# and the input and output directories are owned to match. A user fixed here
# could be refused when writing its output. CI runs the image as a non-root user.
# nosemgrep: dockerfile.security.missing-user.missing-user
CMD ["plname", "--help"]
