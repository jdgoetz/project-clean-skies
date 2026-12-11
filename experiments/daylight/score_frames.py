"""Score each complete scene once with the pilot detector."""

import sys
import time
from pathlib import Path

import numpy as np
import torch

from detect import network, predict
from frames import minutes
from window_config import cache


def score(model, day, wait):
    d = cache / day
    for m in minutes:
        output = d / f"mask{m}.npy"
        if output.exists():
            continue
        src = d / f"scene{m}.npy"
        start = time.monotonic()
        while (
            not src.exists()
            and not (d / f"scene{minutes[-1]}.npy").exists()
            and time.monotonic() - start < wait
        ):
            time.sleep(2)
        if not src.exists():
            print(day, m, "missing", flush=True)
            continue
        with torch.autocast("cpu", dtype=torch.bfloat16):
            values = predict(model, np.load(src).astype("float32") / 255)
        tmp = d / "mask.tmp.npy"
        np.save(tmp, values)
        tmp.replace(output)
        print(day, m, int((values >= 39).sum()), flush=True)


if __name__ == "__main__":
    torch.set_num_threads(6)
    net = network(Path(sys.argv[1]).resolve(), Path(sys.argv[2])).to(
        memory_format=torch.channels_last
    )
    for day in sys.argv[3:]:
        score(net, day, 150)
