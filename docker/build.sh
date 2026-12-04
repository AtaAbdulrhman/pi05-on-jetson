#!/usr/bin/env bash
# Build the Docker image on the Jetson. Takes 10-30 minutes the first time.
# Usage:  bash docker/build.sh            (from the repo folder)
#         LEROBOT_VERSION=0.6.2 bash docker/build.sh
set -euo pipefail
cd "$(dirname "$0")/.."

docker build \
  --build-arg LEROBOT_VERSION="${LEROBOT_VERSION:-0.7.0}" \
  -t pi05-jetson:latest \
  -f docker/Dockerfile .

echo
echo "Done. Test it:"
echo "  docker run --rm --runtime nvidia pi05-jetson:latest python3 -c 'import torch; print(torch.cuda.is_available())'"
