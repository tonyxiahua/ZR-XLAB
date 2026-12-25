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
# build.py records the resolved work directory. Keep it identical at build
# and runtime, including the sources read by shared_z9_build.archive().
RUN --mount=type=tmpfs,target=/src/.build \
    python3 tools/build.py --work-dir .build --jobs 2 && \
    mkdir -p .installed/build .installed/qemu-10.2.4/hw/arm && \
    cp .build/build/qemu-system-aarch64 .installed/build/ && \
    cp .build/qemu-10.2.4/hw/arm/nikon-*.[ch] .installed/qemu-10.2.4/hw/arm/
RUN mv .installed .build
# Use the original validator and archiver without starting a guest.
RUN python3 -I -B - <<'PY'
import os, sys, tempfile
from pathlib import Path
from types import SimpleNamespace

os.environ.update(WL_ZR_WORK="/src/.build", WL_ZR_FIRMWARE="/dev/null")
sys.path.insert(0, "/src/tools/zr")
import shared_z9_build

with tempfile.TemporaryDirectory() as directory:
    receipt = shared_z9_build.validate()
    shared_z9_build.archive(SimpleNamespace(out=Path(directory), data={}), receipt)
    copied = [p for p in Path(directory).rglob("*") if p.is_file()]
    if len(copied) != 70 or len(receipt["compiled_sources"]) != 29:
        raise RuntimeError("Incomplete ZR build archive")
PY
CMD ["sh","-ec","python3 tools/smoke_qemu.py .build/build/qemu-system-aarch64 && python3 tools/check_video_options.py --qemu .build/build/qemu-system-aarch64 --output /tmp/video-options.json && cat /tmp/video-options.json"]
