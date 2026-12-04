#!/usr/bin/env python3
"""
Client for policy_server.py. Use it from your robot code, or run it alone to test.

Test (random pictures, measures speed):
    python policy_client.py --server 127.0.0.1:8765 --ping
    python policy_client.py --server 127.0.0.1:8765 --runs 20 --task "pick up the cube"

In your own code:
    from policy_client import PolicyClient
    client = PolicyClient("127.0.0.1:8765")
    actions = client.infer(images={"observation.images.cam_main": rgb}, state=joints, task="...")
"""

import argparse
import io
import json
import socket
import struct
import time

import numpy as np


class PolicyClient:
    def __init__(self, server: str, timeout: float = 30.0):
        host, port = server.rsplit(":", 1)
        self.sock = socket.create_connection((host, int(port)), timeout=timeout)
        self.sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)

    # -- low level
    def _send(self, arrays: dict) -> None:
        buf = io.BytesIO()
        np.savez(buf, **arrays)
        data = buf.getvalue()
        self.sock.sendall(struct.pack(">I", len(data)) + data)

    def _recv_exact(self, n: int) -> bytes:
        out = bytearray()
        while len(out) < n:
            chunk = self.sock.recv(min(n - len(out), 1 << 20))
            if not chunk:
                raise ConnectionError("server closed the connection")
            out += chunk
        return bytes(out)

    def _recv(self) -> dict:
        (n,) = struct.unpack(">I", self._recv_exact(4))
        with np.load(io.BytesIO(self._recv_exact(n)), allow_pickle=False) as z:
            reply = {k: z[k] for k in z.files}
        if "error" in reply:
            raise RuntimeError(f"server error: {reply['error']}")
        return reply

    # -- high level
    def ping(self) -> dict:
        self._send({"cmd": "ping"})
        return json.loads(str(self._recv()["info"]))

    def infer(self, images: dict, state: np.ndarray, task: str) -> np.ndarray:
        """images: {key: uint8 RGB (H, W, 3)}, state: (state_dim,). Returns (chunk, action_dim)."""
        msg = {"cmd": "infer", "task": task, "observation.state": np.asarray(state, np.float32)}
        for key, img in images.items():
            msg[key] = np.ascontiguousarray(img, dtype=np.uint8)
        self._send(msg)
        reply = self._recv()
        self.last_infer_ms = float(reply["infer_ms"])
        return reply["actions"]

    def close(self) -> None:
        self.sock.close()


def main() -> None:
    p = argparse.ArgumentParser(description="test the pi0.5 policy server")
    p.add_argument("--server", default="127.0.0.1:8765")
    p.add_argument("--ping", action="store_true", help="only print what the model expects")
    p.add_argument("--runs", type=int, default=10)
    p.add_argument("--task", default="pick up the object and put it in the box")
    a = p.parse_args()

    client = PolicyClient(a.server)
    info = client.ping()
    print("server info:", json.dumps(info, indent=2))
    if a.ping:
        return

    rng = np.random.default_rng(0)
    images = {k: rng.integers(0, 255, (*hw, 3), dtype=np.uint8) for k, hw in info["image_keys"].items()}
    state = np.zeros(info["state_dim"], np.float32)

    total, model = [], []
    for i in range(a.runs):
        t0 = time.perf_counter()
        actions = client.infer(images, state, a.task)
        total.append((time.perf_counter() - t0) * 1000)
        model.append(client.last_infer_ms)
        print(f"run {i + 1:2d}: actions {actions.shape}  model {model[-1]:6.0f} ms  round trip {total[-1]:6.0f} ms")

    print(f"\nmedian model time: {np.median(model):.0f} ms   median round trip: {np.median(total):.0f} ms")
    client.close()


if __name__ == "__main__":
    main()
