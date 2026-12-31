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
# from eval_genome import METRIC
# from eval_genome import fitness_single as fitness_single_genome
# from util import load_all_controllers, test_mp

CWD = Path(__file__).resolve().parent
EXPORT_DIR = "exports-n-v"


def config_per_n(n: int, v_range: list[float], w0: float):
    return [
        (
            n,
            v,
            config_from_yaml(
                CWD / "world.yaml", stop_at=10000, n=n, speed_pair=[(v, -w0), (v, w0)]
            ),
        )
        for v in v_range
    ]


def sim_single(config):
    n, v, world_config = config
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
    with open(f"{EXPORT_DIR}/mill-n{n}-v{v:.2f}.json", "w") as f:
        json.dump(metric_history, f, indent=4)


def sim_mp(func, configs, tqdm_kwargs={}):
    process_map(func, configs, **tqdm_kwargs)


if __name__ == "__main__":
    # v_range = np.linspace(0.1, 0.6, 20)
    # n_range = list(range(4, 50 + 1))
    v_range = [0.3, 0.4, 0.5]
    n_range = [6, 8]

    if os.path.exists(EXPORT_DIR):
        shutil.rmtree(EXPORT_DIR)

    os.makedirs(EXPORT_DIR)
    for n in n_range:
        configs = config_per_n(n, v_range, w0=0.6)
        sim_mp(sim_single, configs)
