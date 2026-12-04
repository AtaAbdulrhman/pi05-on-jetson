# π0.5 on NVIDIA Jetson AGX Orin

**Run a fine-tuned π0.5 robot policy (LeRobot) on a Jetson AGX Orin with JetPack 6.**
A general, step-by-step template: fine-tune π0.5 on your own robot data in the cloud, then deploy it on the Jetson next to your robot.

<!-- VIDEO: replace with your own GIF or video (no lab, people or company logos in view)
<p align="center"><img src="media/demo.gif" width="640" alt="π0.5 running on a Jetson, robot doing a pick-and-place task"></p>
-->

![JetPack 6](https://img.shields.io/badge/JetPack-6%20(L4T%20R36)-76B900?logo=nvidia&logoColor=white)
![LeRobot](https://img.shields.io/badge/LeRobot-0.7-FF9D00)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-blue)

## What is this?

[π0.5](https://www.physicalintelligence.company/blog/pi05) is a vision-language-action (VLA) model:
it looks at camera pictures, reads a task sentence like *"pick up the cube and put it in the bowl"*, and
outputs robot joint moves. LeRobot has a PyTorch version of it.

Training needs a big cloud GPU. But a real robot often has only an **edge computer**, like the
NVIDIA Jetson AGX Orin. This repo shows the full path:

```
record demos ─▶ train on Hugging Face Jobs (A100) ─▶ copy model to Jetson ─▶ policy server (Docker, GPU) ─▶ robot
```

## Who is this for?

- You have a robot (any arm, any number of cameras) and a LeRobot dataset of demos.
- You want a **general π0.5 model** fine-tuned on that data.
- You want it to run **on the robot side**, on a Jetson AGX Orin (32 or 64 GB), even offline.

You need: a Jetson AGX Orin with JetPack 6, a Hugging Face account, and a LeRobot dataset.

## Quick start

On the Jetson:

```bash
git clone https://github.com/AtaAbdulrhman/pi05-on-jetson.git
cd pi05-on-jetson

bash scripts/check_jetson.sh                       # 1. is the Jetson ready?
bash docker/build.sh                               # 2. build the image (once, ~20 min)
bash scripts/download_model.sh YOUR_USER/YOUR_PI05_MODEL ~/models/my_pi05   # 3. get a model
MODEL_DIR=~/models/my_pi05 bash docker/run_server.sh                         # 4. start the server
```

In a second terminal:

```bash
cd client
python3 policy_client.py --ping                    # 5. what does the model expect?
python3 policy_client.py --runs 20                 # 6. how fast is it?
```

No model yet? Test everything except the model with `python3 server/policy_server.py --fake`.

## Try it first with a public model (no robot, no training)

Before you train your own model, check that π0.5 runs on your Jetson with the public
LIBERO model from LeRobot (trained on a simulated robot arm):

```bash
bash scripts/download_model.sh lerobot/pi05_libero_finetuned_v044 ~/models/pi05_libero
MODEL_DIR=~/models/pi05_libero bash docker/run_server.sh
```

Second terminal:

```bash
cd client
python3 policy_client.py --ping            # shows the cameras, state size and action size
python3 policy_client.py --runs 20 --task "put the bowl on the plate"
```

**Test:** you get an action chunk back and a median time per chunk. That time is the speed of
π0.5 on *your* Jetson. Now you know the whole path works, and you can go on with your own data.

## Step-by-step guide

| Step | What you do |
|---|---|
| [1. Prepare the Jetson](docs/01_jetson_setup.md) | Check JetPack, Docker, NVIDIA runtime; build the image |
| [2. Train on Hugging Face Jobs](docs/02_train_on_hf_jobs.md) | Fine-tune π0.5 on your dataset in the cloud |
| [3. Move the model by USB](docs/03_move_model_by_usb.md) | Offline Jetson? Split the 8+ GB file for a FAT32 USB, join and check it |
| [4. Run the server](docs/04_run_the_server.md) | Start π0.5 on the GPU, connect your robot code |
| [5. Speed and lessons](docs/05_speed_and_tips.md) | Sync vs async, denoising steps, tips |

Every step ends with a **Test:** so you know it worked before you go on.

## Repo layout

```
docker/   Dockerfile, build.sh, run_server.sh   (Jetson image with LeRobot + π0.5)
server/   policy_server.py                      (loads the model, answers over TCP)
client/   policy_client.py                      (send pictures + joints, get actions)
          robot_loop_example.py                 (template loop with a safety check)
scripts/  check_jetson.sh, download_model.sh, split_for_usb.sh, join_from_usb.sh
docs/     the 5 steps
```

The client needs only `numpy`, so your robot code can stay in its own Python environment.

## Lessons in one minute

- Use **Docker with a Jetson PyTorch** image. A normal `pip install torch` has no Jetson GPU support.
- **Lock torch** when you install LeRobot, or pip replaces it.
- **Same LeRobot version, camera names and task sentence** for training and running.
- **FAT32 USB** can not hold files over 4 GB: split, copy, join, check SHA256.
- π0.5 is a big model for an edge GPU: measure your chunk time, then pick sync or async mode (see step 5).
- Keep a **jump limit** in your robot loop and test in `--dry` mode first.

## Credits

- [Physical Intelligence](https://www.physicalintelligence.company/) for π0 / π0.5 and [OpenPI](https://github.com/Physical-Intelligence/openpi)
- [Hugging Face LeRobot](https://github.com/huggingface/lerobot) for the PyTorch π0.5 and the training tools
- [jetson-containers](https://github.com/dusty-nv/jetson-containers) by Dustin Franklin for Jetson PyTorch images

## License

Code in this repo: MIT. The π0.5 weights have their own license (Gemma terms, see the
[model card](https://huggingface.co/lerobot/pi05_base)).

---

Made by [Abdurrahman Abdullah](https://github.com/AtaAbdulrhman) · Robotics & Physical AI ·
[Hugging Face](https://huggingface.co/ataabdulrhman)
