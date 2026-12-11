"""Apply ContrAI's CoaT-U to GOES East, saving mask scores for attribution."""

import hashlib
import sys
from pathlib import Path

import netCDF4
import numpy as np
import torch

from acquire import ages, cache, days
from geometry import pixel_index


def network(root, weights):
    assert (
        hashlib.md5(weights.read_bytes()).hexdigest()
        == "705a61101cd66d1fdbe5f795bce48d5e"
    )
    sys.path.insert(0, str(root / "contrai/models/semantic_segmentation"))
    # The final checkpoint contains the full encoder. Skip the optional backbone download.
    from coat import weight_loader

    weight_loader.ensure_local_weight = lambda kind: None
    from coat.CoaT_U import CoaT_U

    model = CoaT_U(pre=None)
    model.load_state_dict(torch.load(weights, map_location="cpu", weights_only=True))
    return model.eval()


def image(folder, age, xy, multiband=None):
    channels = {}
    for band in [11, 13, 14, 15]:
        with netCDF4.Dataset(multiband or folder / f"{age}_{band}.nc") as f:
            x, y = f["x"][:].data.astype(float), f["y"][:].data.astype(float)
            col, row = [
                np.rint((a - b[0]) * (len(b) - 1) / (b[-1] - b[0])).astype(int)
                for a, b in zip(xy, [x, y])
            ]
            assert (
                row.min() >= 0
                and col.min() >= 0
                and row.max() < len(y)
                and col.max() < len(x)
            )
            if multiband and not np.all(
                f[f"DQF_C{band}"][:].filled(255)[row, col] == 0
            ):
                raise ValueError("Multiband quality flag")
            channels[band] = f[f"CMI_C{band}" if multiband else "CMI"][:].filled(
                np.nan
            )[row, col]
    red = (channels[15] - channels[13] + 4) / 6
    green = (channels[14] - channels[11] + 4) / 9
    blue = (channels[13] - 243) / 60
    rgb = np.stack([red, green, blue]).clip(0, 1)
    if not np.isfinite(rgb).all():
        raise ValueError("Missing brightness temperatures")
    return rgb


@torch.inference_mode()
def predict(model, rgb):
    ny, nx = rgb.shape[-2:]
    out = np.zeros((ny, nx), np.uint8)
    for i in range(0, ny, 256):
        for j in range(0, nx, 256):
            tile = torch.from_numpy(rgb[:, i : i + 256, j : j + 256].copy()).float()
            scores = model(tile[None]).float().sigmoid()[0, 0].numpy()
            out[i : i + 256, j : j + 256] = np.rint(scores * 255)
    return out


if __name__ == "__main__":
    torch.set_num_threads(6)
    net = network(Path(sys.argv[1]).resolve(), Path(sys.argv[2]))
    # Match the two passes of the original run, including its inference precision.
    import copy

    fast = copy.deepcopy(net).to(memory_format=torch.channels_last)
    xy = pixel_index()

    def remaining(d):
        return sum(not (cache / d / f"mask{a}.npy").exists() for a in ages)

    for day in sorted(days, key=remaining):
        if not all(
            (cache / day / f"{a}_{b}.nc").exists()
            for a in ages
            for b in [11, 13, 14, 15]
        ):
            continue
        folder = cache / day
        for age in ages:
            dest = folder / f"mask{age}.npy"
            if dest.exists():
                continue
            if not all((folder / f"{age}_{b}.nc").exists() for b in (11, 13, 14, 15)):
                continue
            try:
                original_pass = (
                    day in {"20240101", "20240201", "20240301"} and age > 0
                ) or (day == "20240401" and age in (20, 40))
                rgb = image(folder, age, xy)
                with torch.autocast(
                    "cpu", dtype=torch.bfloat16, enabled=not original_pass
                ):
                    scores = predict(net if original_pass else fast, rgb)
                np.save(dest, scores)
                print(day, age, (scores >= 39).sum(), (scores >= 128).sum(), flush=True)
            except ValueError as e:
                print(day, age, e, flush=True)
