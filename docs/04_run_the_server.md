# Step 4: Run π0.5 on the Jetson

The model runs in a small **server** (in Docker, on the GPU). Your robot code is a **client**:
it sends camera pictures + joint positions and gets back a chunk of actions (default 50 steps).

```
 robot code (client)  ── pictures + joints + task ──▶  policy_server.py (Docker, GPU)
                      ◀── 50 future joint targets ──
```

Why a server? The model loads once (about 1 minute) and stays in GPU memory. You can restart
your robot code many times without loading the model again. The robot code also does not need
PyTorch, so it can live in its own Python environment.

## 4.1 Test the network first (no model, no GPU)

```bash
python3 server/policy_server.py --fake --port 8765
```

In a second terminal:

```bash
cd client
python3 policy_client.py --server 127.0.0.1:8765 --runs 5
```

**Test:** you see `actions (50, 7)` five times. The server and client talk.

## 4.2 Start the real server

```bash
MODEL_DIR=~/models/pi05_YOUR_TASK bash docker/run_server.sh
```

**Test:** after about a minute you see `model loaded`, two `warm-up` lines and
`ready on 127.0.0.1:8765`.

## 4.3 Ask the model what it expects

```bash
cd client
python3 policy_client.py --server 127.0.0.1:8765 --ping
```

**Test:** you see your camera names (`image_keys`), `state_dim` and `action_dim`. Your robot
code must send exactly these camera names.

## 4.4 Measure the speed

```bash
python3 policy_client.py --server 127.0.0.1:8765 --runs 20
```

**Test:** the last line shows the median time per chunk. Write it down: you need it to choose
sync or async mode in [Step 5](05_speed_and_tips.md).

## 4.5 Connect your robot

Open `client/robot_loop_example.py` and fill in the 3 methods of `MyRobot`
(`get_state`, `get_images`, `send_action`). Then:

```bash
python3 robot_loop_example.py --server 127.0.0.1:8765 --dry
```

**Test:** it prints actions and moves nothing. Check the numbers look like real joint angles
(close to the robot's current position). Only then run without `--dry`, at low speed, with a
hand on the E-stop.

### Safety

- Keep the jump check (`--max-jump`, default 0.35 rad per step). It stops the loop when the
  model asks for a big sudden move. Do not raise it to "fix" a refusal; find out why first.
- First runs: same scene as in your demos, slow speed, nobody inside the robot's reach.
- The server listens on `127.0.0.1` only. Use `--host 0.0.0.0` only on a trusted, private network,
  never on the internet: there is no login.

Next: [Step 5: Speed and tips](05_speed_and_tips.md)
