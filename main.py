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


def config_per_n(n: int, v_range: list[float], w0: float, out_dir: str):
    return [
        (
            f"{out_dir}/mill-n{n}-v{v:.2f}.json",
            config_from_yaml(
                CWD / "world.yaml", stop_at=10000, n=n, speed_pair=[(v, -w0), (v, w0)]
            ),
        )
        for v in v_range
    ]


def sim_single(config):
    out_path, world_config = config
    metric_history: list[dict[str, float]] = []

    def metric_callback(world, _screen):
        nonlocal metric_history
        values = {m.name: m.value for m in world.metrics}
        values["timestep"] = world.total_steps
        metric_history.append(values)

    world = run_sim(
        world_config,
        show_gui=False,
        framerate_limit=500,
        subscribers=[WorldSubscriber(metric_callback)],
    )

    # TODO(mabay): `n` does not ncessarily equal the population length,
    # especially if multiple species are considered. So adjust this when
    # this assumption fails
    n = len(world.population)
    with open(out_path, "w") as f:
        json.dump(metric_history, f, indent=4)


def sim_mp(func, configs, tqdm_kwargs={}):
    process_map(func, configs, **tqdm_kwargs)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("-d", "--output_dir", type=str,
    help="Directory to write history into")
    args = parser.parse_args()

    w0 = 0.6
    # v_range = np.linspace(0.1, 0.6, 30)
    # n_range = list(range(4, 50 + 1))
    n_range = [12, 14]
    v_range = [0.2, 0.4]
    out_dir = f"{args.output_dir}/exports-n-v"
    if os.path.exists(out_dir):
        shutil.rmtree(out_dir)

    os.makedirs(out_dir)
    for n in n_range:
        configs = config_per_n(n, v_range, w0, str(out_dir))
        sim_mp(sim_single, configs)
