# Build context: a git archive of the pinned zr-qemu commit only.
FROM debian:trixie-slim@sha256:faa19aad47c2bab02ff384beff2e98af8a452d6a089015a639b502e123d48979
LABEL org.opencontainers.image.source="https://github.com/WonderLantern/zr-qemu" \
      org.opencontainers.image.revision="a188b3726b91eab6ae7ea217d0550f62887d10cf"
ENV PYTHONDONTWRITEBYTECODE=1
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
    build-essential ca-certificates ninja-build patch pkg-config python3-venv \
    python3-numpy python3-pil libglib2.0-dev libpixman-1-dev zlib1g-dev \
    libfdt-dev libjpeg-dev libx265-dev libx264-dev exfatprogs xz-utils && \
    rm -rf /var/lib/apt/lists/*
WORKDIR /src
COPY --chown=1000:1000 . /src/
RUN chown 1000:1000 /src
USER 1000:1000
ENV HOME=/tmp
RUN sh tests/run.sh
# Discard the upstream tarball and object tree with the temporary build mount.
RUN --mount=type=tmpfs,target=/tmp ln -s /tmp/qbuild .build && mkdir /tmp/qbuild && \
    python3 tools/build.py --work-dir .build --jobs 2 && \
    unlink .build && mkdir -p .build/build && cp /tmp/qbuild/build/qemu-system-aarch64 .build/build/
CMD ["sh","-ec","python3 tools/smoke_qemu.py .build/build/qemu-system-aarch64 && python3 tools/check_video_options.py --qemu .build/build/qemu-system-aarch64 --output /tmp/video-options.json && cat /tmp/video-options.json"]
