# Step 5: Speed and lessons learned

## Where the time goes

π0.5 makes a chunk of actions by **denoising** (flow matching): it starts from noise and
cleans it in N steps (`--steps`, default 10). Each step runs the action expert again.
So time per chunk grows with:

- the number of denoising steps (`STEPS=5` is faster, but motion can wiggle more),
- the number of cameras and the image size,
- the precision (`bfloat16` is faster than `float32` on Orin).

Measure with `client/policy_client.py --runs 20` after each change.

## 3 ways to use a slow model

1. **Sync (simple, safest):** stop, think, play 15–25 actions, stop, think...
   The robot pauses a little between chunks. Start here.
2. **Async (smoother):** ask for the next chunk *while* the robot plays the current one.
   This only works when the model is faster than the robot uses up actions:
   `plan time < steps_played / control_hz`. Example: 15 steps at 15 Hz = 1.0 s, so the model must
   answer in under 1.0 s; if not, slow the robot down or play more steps per chunk.
3. **Blend chunks:** when a new chunk arrives, mix the first few actions with the old chunk
   (a short moving average). This removes small jumps between chunks.

## Notes on JetPack 6

- `sudo jetson_clocks`: measure it, the gain is often small.
- `torch.compile` may not work with every Jetson PyTorch build. Test it before you rely on it.
- Faster runtimes (for example TensorRT builds of VLA models) often need **JetPack 7.2**
  (Jetson Linux 39.2, released June 2026, supports the Orin family). This guide stays on
  JetPack 6 because many robot setups can not change JetPack. If you can upgrade, it is worth a try.

## Lessons learned

- **Same versions everywhere.** Train and run with the same LeRobot version. Processor files
  and config fields change between versions.
- **Same camera names, order and size** as in training. Wrong camera = the model still runs
  but does nonsense.
- **Same task sentence** as in training, word for word.
- **Warm up.** The first 1–2 runs after loading are slow. The server does them before it says `ready`.
- **Offline is good.** Set `HF_HUB_OFFLINE=1` on the robot, so nothing downloads at run time.
- **Free the GPU.** If you run other models on the Jetson (an LLM, a vision model), stop them
  before a live run. π0.5 needs the memory and the GPU time.
- **Big files on FAT32 USB:** split them (see [Step 3](03_move_model_by_usb.md)) and check SHA256.
- **Clean data beats more data.** Demos that start and end in the same home pose, with one
  clear task sentence, usually train better than more, messy demos.

## Links

- LeRobot π0.5 docs: https://huggingface.co/docs/lerobot/pi05
- OpenPI (original π0 / π0.5 code by Physical Intelligence): https://github.com/Physical-Intelligence/openpi
- jetson-containers: https://github.com/dusty-nv/jetson-containers
- Hugging Face Jobs: https://huggingface.co/docs/hub/jobs
