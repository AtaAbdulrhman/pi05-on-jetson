# Step 2: Fine-tune π0.5 on Hugging Face Jobs

The Jetson is good for **running** π0.5, not for **training** it. π0.5 has about 4 billion
parameters and needs a big GPU (A100 40/80 GB) to fine-tune. A simple way to train in the cloud is
[Hugging Face Jobs](https://huggingface.co/docs/hub/jobs): no server to set up, you pay by the second.

## 2.1 Before you start

1. A LeRobot dataset on the Hugging Face Hub (recorded with `lerobot-record`, or converted
   from your own format). Keep it **private** if it shows your lab or work.
2. A Hugging Face account with a payment method (Jobs is paid).
3. Accept the license of [google/paligemma-3b-pt-224](https://huggingface.co/google/paligemma-3b-pt-224)
   (π0.5 uses its tokenizer).
4. On your computer (not the Jetson):

```bash
pip install "lerobot[pi]"      # same version you will use on the Jetson
hf auth login
```

## 2.2 Start the training job

`lerobot-train` can send the job to Hugging Face for you with `--job.target`:

```bash
lerobot-train \
  --dataset.repo_id=YOUR_USER/YOUR_DATASET \
  --policy.type=pi05 \
  --policy.pretrained_path=lerobot/pi05_base \
  --policy.repo_id=YOUR_USER/pi05_YOUR_TASK \
  --policy.push_to_hub=true \
  --policy.private=true \
  --policy.dtype=bfloat16 \
  --policy.gradient_checkpointing=true \
  --policy.device=cuda \
  --batch_size=32 \
  --steps=10000 \
  --save_freq=2000 \
  --output_dir=outputs/pi05_YOUR_TASK \
  --job.target=a100-large \
  --job.timeout=20h
```

**Test:** the command prints a job id and a link. Open it and check the log shows the loss going down.
You can also run `hf jobs ps` to see your jobs.

### How many steps?

Robot imitation learning usually needs **5 to 10 epochs** over the data.

```
steps ≈ epochs × total_frames / batch_size
```

Example: 50 demos × 30 s × 30 fps ≈ 45,000 frames. 7 epochs at batch 32 → about 10,000 steps.
This takes many hours on one A100. See the
[LeRobot hardware guide](https://huggingface.co/docs/lerobot/hardware_guide) for time estimates.

### Tips

- **Normalization error** `QUANTILES normalization mode requires q01 and q99 stats`:
  your dataset is from an older LeRobot. Either recompute stats with `lerobot-edit-dataset`
  (see the [LeRobot π0.5 docs](https://huggingface.co/docs/lerobot/pi05)), or add
  `--policy.normalization_mapping='{"ACTION": "MEAN_STD", "STATE": "MEAN_STD", "VISUAL": "IDENTITY"}'`.
- **Camera names** must match between training and the robot. Write them down.
- **One task sentence per skill**, and use the exact same sentence on the robot.
- **Check your data before you pay for GPUs**: a few broken episodes can crash a 20 h job.
  When you copy recordings by USB, check them (`rsync -c` or SHA256), files can be damaged in copy.
- Set `--job.timeout` with some extra time. When time runs out, the job stops and you lose the last part.
- Flags change between LeRobot versions. If a flag is not found, run `lerobot-train --help`.

## 2.3 Download the model to the Jetson

If the Jetson has internet:

```bash
bash scripts/download_model.sh YOUR_USER/pi05_YOUR_TASK ~/models/pi05_YOUR_TASK
```

**Test:** `ls ~/models/pi05_YOUR_TASK` shows `config.json`, `model.safetensors` and
`policy_preprocessor*` / `policy_postprocessor*` files.

No internet on the Jetson? See [Step 3: Move the model by USB](03_move_model_by_usb.md).

Next: [Step 3](03_move_model_by_usb.md) or [Step 4: Run the server](04_run_the_server.md)
