# The base image decides what programs the plugin can call. Start from the
# image that already carries the hard-to-install part (a CUDA runtime, FreeSurfer,
# a conda environment) and add Python to it, or start here and add packages below.
# See docs/how-to.md, "Add a program that is not Python".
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
ARG SRCDIR=/usr/local/src/pl-plname
COPY . ${SRCDIR}
RUN pip install --no-cache-dir ${SRCDIR} && rm -rf ${SRCDIR}

WORKDIR /
CMD ["plname", "--help"]
