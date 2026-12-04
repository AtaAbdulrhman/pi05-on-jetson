#!/usr/bin/env python3
"""
Small TCP server that runs a pi0.5 (LeRobot) policy and returns action chunks.

One request = one observation in, one chunk of actions out.

Message format (both ways):
    4 bytes  big-endian length N
    N bytes  a NumPy .npz file (no pickle)

Request keys:
    "cmd"                       "ping" or "infer"
    "task"                      the task sentence (string)
    "observation.state"         float32, shape (state_dim,)
    "observation.images.<cam>"  uint8, shape (H, W, 3), RGB

Reply keys:
    ping  -> "info"     JSON string (expected keys, shapes, settings)
    infer -> "actions"  float32, shape (chunk_size, action_dim)
             "infer_ms" float, time the model took
    error -> "error"    string

Run:
    python policy_server.py --model ~/models/my_pi05 --port 8765
    python policy_server.py --fake --port 8765      # no GPU, no model: test the network only
"""

import argparse
import io
import json
import socket
import struct
import time
import traceback

import numpy as np

# ---------------------------------------------------------------- messages

def send_msg(sock: socket.socket, arrays: dict) -> None:
    buf = io.BytesIO()
    np.savez(buf, **arrays)
    data = buf.getvalue()
    sock.sendall(struct.pack(">I", len(data)) + data)


def _recv_exact(sock: socket.socket, n: int) -> bytes:
    chunks = []
    while n > 0:
        chunk = sock.recv(min(n, 1 << 20))
        if not chunk:
            raise ConnectionError("client closed the connection")
        chunks.append(chunk)
        n -= len(chunk)
    return b"".join(chunks)


def recv_msg(sock: socket.socket) -> dict:
    (n,) = struct.unpack(">I", _recv_exact(sock, 4))
    data = _recv_exact(sock, n)
    with np.load(io.BytesIO(data), allow_pickle=False) as z:
        return {k: z[k] for k in z.files}


# ---------------------------------------------------------------- policies

class FakePolicy:
    """Returns zeros. Use it to test the network and your robot loop safely."""

    def __init__(self, state_dim: int = 7, action_dim: int = 7, chunk: int = 50):
        self.state_dim, self.action_dim, self.chunk = state_dim, action_dim, chunk

    def info(self) -> dict:
        return {
            "fake": True,
            "image_keys": {"observation.images.cam_main": [224, 224]},
            "state_dim": self.state_dim,
            "action_dim": self.action_dim,
            "chunk_size": self.chunk,
        }

    def infer(self, obs: dict, task: str) -> np.ndarray:
        time.sleep(0.05)
        return np.zeros((self.chunk, self.action_dim), dtype=np.float32)


class Pi05Policy:
    """Loads a LeRobot pi0.5 checkpoint (local folder or Hub id) and runs it on the GPU."""

    def __init__(self, model: str, steps: int, dtype: str, device: str):
        import torch

        # Import paths moved between LeRobot versions; try new first, then old.
        try:
            from lerobot.configs import PreTrainedConfig
        except ImportError:
            from lerobot.configs.policies import PreTrainedConfig
        from lerobot.policies.factory import make_pre_post_processors
        from lerobot.policies.pi05 import PI05Policy

        self.torch = torch
        self.device = torch.device(device)

        cfg = PreTrainedConfig.from_pretrained(model)
        cfg.device = device
        if steps > 0:
            cfg.num_inference_steps = steps  # fewer steps = faster, a bit less smooth
        if dtype:
            # Newer LeRobot stores dtype as torch.dtype, older as a string.
            want = torch.bfloat16 if dtype == "bfloat16" else torch.float32
            cfg.dtype = want if isinstance(cfg.dtype, torch.dtype) else dtype

        t0 = time.time()
        self.policy = PI05Policy.from_pretrained(model, config=cfg).to(self.device).eval()
        self.pre, self.post = make_pre_post_processors(
            self.policy.config,
            model,
            preprocessor_overrides={"device_processor": {"device": device}},
        )
        print(f"[server] model loaded in {time.time() - t0:.1f} s")

        c = self.policy.config
        # "empty_camera" slots are filled by the model itself, the client does not send them.
        self.image_keys = {
            k: list(v.shape[1:]) for k, v in c.image_features.items() if "empty_camera" not in k
        }
        self.state_dim = int(c.robot_state_feature.shape[0]) if c.robot_state_feature else 0
        self.action_dim = int(c.action_feature.shape[0])
        self.chunk = int(c.chunk_size)
        self.steps = int(c.num_inference_steps)

    def info(self) -> dict:
        return {
            "fake": False,
            "image_keys": self.image_keys,
            "state_dim": self.state_dim,
            "action_dim": self.action_dim,
            "chunk_size": self.chunk,
            "num_inference_steps": self.steps,
        }

    def _to_batch(self, obs: dict, task: str) -> dict:
        torch = self.torch
        batch = {}
        for key in self.image_keys:
            if key not in obs:
                raise KeyError(f"missing camera '{key}'. Model expects: {list(self.image_keys)}")
            img = torch.from_numpy(obs[key]).to(self.device)        # H, W, 3 uint8
            img = img.permute(2, 0, 1).float().div_(255.0)           # 3, H, W in [0, 1]
            batch[key] = img.unsqueeze(0)
        state = torch.from_numpy(obs["observation.state"].astype(np.float32)).to(self.device)
        batch["observation.state"] = state.unsqueeze(0)
        batch["task"] = task
        return batch

    def infer(self, obs: dict, task: str) -> np.ndarray:
        torch = self.torch
        with torch.inference_mode():
            batch = self.pre(self._to_batch(obs, task))
            chunk = self.policy.predict_action_chunk(batch)  # 1, chunk, action_dim (normalized)
            chunk = self.post(chunk)                          # back to robot units
        return chunk[0].float().cpu().numpy()[:, : self.action_dim]


# ---------------------------------------------------------------- server

def serve(policy, host: str, port: int) -> None:
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind((host, port))
    srv.listen(1)
    print(f"[server] ready on {host}:{port}  (Ctrl+C to stop)")

    while True:
        conn, addr = srv.accept()
        conn.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        print(f"[server] client {addr[0]} connected")
        try:
            while True:
                msg = recv_msg(conn)
                cmd = str(msg.get("cmd", "infer"))
                if cmd == "ping":
                    send_msg(conn, {"info": json.dumps(policy.info())})
                    continue
                try:
                    t0 = time.perf_counter()
                    actions = policy.infer(msg, str(msg.get("task", "")))
                    ms = (time.perf_counter() - t0) * 1000.0
                    send_msg(conn, {"actions": actions.astype(np.float32), "infer_ms": np.float32(ms)})
                    print(f"[server] chunk {actions.shape} in {ms:.0f} ms")
                except Exception as e:  # keep the server alive, tell the client
                    traceback.print_exc()
                    send_msg(conn, {"error": f"{type(e).__name__}: {e}"})
        except ConnectionError:
            print("[server] client left")
        finally:
            conn.close()


def main() -> None:
    p = argparse.ArgumentParser(description="pi0.5 policy server")
    p.add_argument("--model", help="local folder or Hugging Face id of a LeRobot pi0.5 checkpoint")
    p.add_argument("--fake", action="store_true", help="no model, return zeros (network test)")
    p.add_argument("--host", default="127.0.0.1", help="use 0.0.0.0 only on a trusted local network")
    p.add_argument("--port", type=int, default=8765)
    p.add_argument("--steps", type=int, default=10, help="denoising steps (10 = default)")
    p.add_argument("--dtype", default="bfloat16", choices=["bfloat16", "float32"])
    p.add_argument("--device", default="cuda")
    p.add_argument("--warmup", type=int, default=2, help="dummy runs before serving")
    a = p.parse_args()

    if a.fake:
        policy = FakePolicy()
    else:
        if not a.model:
            p.error("--model is required (or use --fake)")
        policy = Pi05Policy(a.model, a.steps, a.dtype, a.device)

    # Warm-up: the first runs are slow (CUDA kernels load), so do them now.
    info = policy.info()
    dummy = {k: np.zeros((*hw, 3), np.uint8) for k, hw in info["image_keys"].items()}
    dummy["observation.state"] = np.zeros(info["state_dim"], np.float32)
    for i in range(a.warmup):
        t0 = time.perf_counter()
        policy.infer(dummy, "warm up")
        print(f"[server] warm-up {i + 1}/{a.warmup}: {(time.perf_counter() - t0) * 1000:.0f} ms")

    print("[server] info:", json.dumps(info))
    serve(policy, a.host, a.port)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n[server] stopped")
