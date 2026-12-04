# pi0.5 (LeRobot) on NVIDIA Jetson AGX Orin, JetPack 6 (L4T R36.x)
#
# Base image: PyTorch 2.7 + CUDA 12.8 built for Jetson by the jetson-containers project.
# We keep its torch/torchvision (built for the Jetson GPU) and install LeRobot on top.

ARG BASE_IMAGE=dustynv/pytorch:2.7-r36.4.0-cu128-24.04
FROM ${BASE_IMAGE}

# The base image points pip at a Jetson mirror. If that mirror is down, pip fails.
# The normal PyPI works for everything we add here.
ENV PIP_INDEX_URL=https://pypi.org/simple \
    PIP_NO_CACHE_DIR=1 \
    PYTHONUNBUFFERED=1

# libsndfile1: needed by a LeRobot dependency (soundfile). git: pip install from git.
RUN apt-get update && apt-get install -y --no-install-recommends \
        git libsndfile1 ffmpeg \
    && rm -rf /var/lib/apt/lists/*

# Use the SAME LeRobot version you trained with.
ARG LEROBOT_VERSION=0.7.0

# Lock torch/torchvision to the Jetson builds, so pip can not replace them
# with normal (non-Jetson) wheels. This is the most common way to break CUDA.
RUN python3 -c "import torch, torchvision; print(f'torch=={torch.__version__}'); print(f'torchvision=={torchvision.__version__}')" > /tmp/jetson-lock.txt \
    && cat /tmp/jetson-lock.txt \
    && pip install -c /tmp/jetson-lock.txt "lerobot[pi]==${LEROBOT_VERSION}" \
    && python3 -c "import torch, lerobot; print('torch', torch.__version__, '| lerobot', lerobot.__version__)"

WORKDIR /app
COPY server/ /app/server/
COPY client/ /app/client/

EXPOSE 8765
CMD ["python3", "/app/server/policy_server.py", "--help"]
