# Step 1: Prepare the Jetson

Goal: a Jetson AGX Orin with JetPack 6, Docker and the NVIDIA runtime, ready to build the image.

## 1.1 Get the code

```bash
git clone https://github.com/AtaAbdulrhman/pi05-on-jetson.git
cd pi05-on-jetson
```

## 1.2 Check the Jetson

```bash
bash scripts/check_jetson.sh
```

**Test:** the last line says `ALL GOOD`. If not, fix each `[FIX]` line and run it again.

> Tip: do not update JetPack or the NVIDIA driver on a Jetson that other software depends on
> (robot drivers, camera drivers). This guide works on JetPack 6 as it is.

## 1.3 Full speed (optional)

```bash
sudo nvpmodel -m 0      # MAXN power mode
```

You can also try `sudo jetson_clocks`. Measure before and after (step 4.4); the gain is often small.

## 1.4 Build the Docker image

```bash
bash docker/build.sh
```

This takes 10 to 30 minutes the first time. The image is about 15 GB.

**Test:**

```bash
docker run --rm --runtime nvidia pi05-jetson:latest \
  python3 -c "import torch, lerobot; print(torch.cuda.is_available(), lerobot.__version__)"
```

You should see `True 0.7.0` (or the LeRobot version you chose).

### Why Docker?

The normal `pip install torch` gives a PyTorch **without** Jetson GPU support.
The base image (`dustynv/pytorch`, from the
[jetson-containers](https://github.com/dusty-nv/jetson-containers) project) has a PyTorch
built for the Jetson. The Dockerfile locks that torch version, so installing LeRobot can not
replace it.

### Common problems

| Problem | Fix |
|---|---|
| `pip` fails to reach a `jetson-ai-lab` index | The Dockerfile already sets `PIP_INDEX_URL=https://pypi.org/simple`. |
| `OSError: sndfile library not found` | `libsndfile1` is installed in the Dockerfile. Rebuild. |
| `torch.cuda.is_available()` is `False` | Run with `--runtime nvidia`. Check `scripts/check_jetson.sh`. |
| Model was trained with another LeRobot version | Build with the same version: `LEROBOT_VERSION=0.6.2 bash docker/build.sh` (older LeRobot may need a Python 3.10 base image). |

Next: [Step 2: Train on Hugging Face Jobs](02_train_on_hf_jobs.md)
