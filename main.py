import argparse
from datetime import datetime
import shutil
import os
import json
from pathlib import Path

import numpy as np

os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"
from swarmsim.util.processing.multicoreprocessing import process_map
from swarmsim.world.subscribers.WorldSubscriber import WorldSubscriber
from swarmsim import config_from_yaml, run_sim

CWD = Path(__file__).resolve().parent
EXPORT_DIR = "/scratch/mabayneh/swarmplots/exports-nvw-jan-01-2027"


def sim_single(config):
    n, v, w, world_config = config
    metric_history: list[dict[str, float]] = []

    def metric_callback(world, _screen):
        nonlocal metric_history
        values = {m.name: m.value for m in world.metrics}
        values["timestep"] = world.total_steps
        metric_history.append(values)

    world = run_sim(
        world_config,
        show_gui=False,
        framerate_limit=1000,
        subscribers=[WorldSubscriber(metric_callback)],
    )

    with open(f"{EXPORT_DIR}/mill-n{n}-v{v:.2f}-w{w:.2f}.json", "w") as f:
        json.dump({"n": n, "v": v, "w": w, "history": metric_history}, f)


if __name__ == "__main__":
    v_step, w_step = 0.02, 0.1
    w_range = [0.2 + i * w_step for i in range(10)]
    v_range = [0.27] + [0.1 + i * v_step for i in range(20)]
    n_range = list(range(4, 60 + 1, 2))

    # # NOTE(mabay): Crude estimation as to how long these sims will take
    # secs_per_sim = 6
    # hours = secs_per_sim * len(w_range) * len(v_range) * len(n_range) / 3600
    # print("w", len(w_range), w_range)
    # print("v", len(v_range), v_range)
    # print("n", len(n_range), n_range)
    # print(hours)

    assert not os.path.exists(EXPORT_DIR), f"Either move or remove this folder: {EXPORT_DIR}"
    os.makedirs(EXPORT_DIR)
    configs = []
    for n in n_range:
        for v in v_range:
            for w in w_range:
                configs.append((
                    n,
                    v,
                    w,
                    config_from_yaml(
                        CWD / "world.yaml",
                        stop_at=10000,
                        n=n,
                        speed_pair=[(v, -w), (v, w)],
                    ),
                ))

    tqdm_kwargs = {}
    process_map(sim_single, configs, **tqdm_kwargs)
