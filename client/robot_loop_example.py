#!/usr/bin/env python3
"""
Example robot loop: ask the server for a chunk of actions, play part of it, repeat.

This file has NO real robot code. Fill in the MyRobot class for your robot.
Start with --dry (prints actions, moves nothing). Keep a hand on the E-stop
the first time you run a real robot.

    python robot_loop_example.py --server 127.0.0.1:8765 --dry
    python robot_loop_example.py --server 127.0.0.1:8765 --steps-per-chunk 15 --hz 15
"""

import argparse
import time

import numpy as np

from policy_client import PolicyClient


class MyRobot:
    """Replace the 3 methods with your robot's API (joint positions in radians)."""

    def __init__(self, state_dim: int, image_keys: dict):
        self.state_dim = state_dim
        self.image_keys = image_keys

    def get_state(self) -> np.ndarray:
        return np.zeros(self.state_dim, np.float32)  # TODO: read joints (+ gripper)

    def get_images(self) -> dict:
        # TODO: read cameras. Same camera order, size and RGB colour as in your training data.
        return {k: np.zeros((*hw, 3), np.uint8) for k, hw in self.image_keys.items()}

    def send_action(self, action: np.ndarray) -> None:
        pass  # TODO: send joint targets to the robot


def safe(action: np.ndarray, state: np.ndarray, max_jump: float) -> bool:
    """Refuse a target that is far from where the robot is now. Never remove this check."""
    jump = np.max(np.abs(action - state))
    if jump > max_jump:
        print(f"[safety] refused: jump {jump:.3f} rad > {max_jump} rad")
        return False
    return True


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--server", default="127.0.0.1:8765")
    p.add_argument("--task", default="pick up the object and put it in the box")
    p.add_argument("--steps-per-chunk", type=int, default=15, help="actions to play before asking again")
    p.add_argument("--hz", type=float, default=15.0, help="control rate (use your data's fps)")
    p.add_argument("--duration", type=float, default=60.0, help="seconds")
    p.add_argument("--max-jump", type=float, default=0.35, help="max change per step in rad")
    p.add_argument("--dry", action="store_true", help="print only, never move the robot")
    a = p.parse_args()

    client = PolicyClient(a.server)
    info = client.ping()
    robot = MyRobot(info["state_dim"], info["image_keys"])
    print(f"model: state {info['state_dim']}, action {info['action_dim']}, chunk {info['chunk_size']}")

    period = 1.0 / a.hz
    t_end = time.time() + a.duration
    while time.time() < t_end:
        state = robot.get_state()
        chunk = client.infer(robot.get_images(), state, a.task)
        print(f"new chunk in {client.last_infer_ms:.0f} ms")

        for action in chunk[: a.steps_per_chunk]:
            t0 = time.time()
            if not safe(action, state, a.max_jump):
                print("[safety] stopping")
                return
            if a.dry:
                print("  action:", np.round(action[:7], 3), "...")
            else:
                robot.send_action(action)
            state = action  # next check compares to the last target
            time.sleep(max(0.0, period - (time.time() - t0)))

    client.close()


if __name__ == "__main__":
    main()
