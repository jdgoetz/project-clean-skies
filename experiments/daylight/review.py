"""Plot diagnostic GOES infrared composites and detector outlines for one family."""

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from associate import project
from window_config import cache, nx, ny
from winds import Flow


def draw(day, family, path):
    d = cache / day
    cloud = pd.read_parquet(d / "linked.pq")
    cloud = cloud[cloud.family == family].sort_values("minute")
    m = pd.read_csv(d / "screened.csv")
    match = m[(m.family == family) & (m.offset == 0)].iloc[0]
    legs = pd.read_parquet(d / "legs.pq")
    start = cloud.minute.min()
    legs = legs[
        (legs.flight == match.flight) & legs.time.between(start - 35, start - 3)
    ]
    flow = Flow(day)
    times = [int(match.prior_minute), start, cloud.minute.iloc[2]]
    times += list(
        cloud.minute.iloc[np.rint(np.linspace(3, len(cloud) - 1, 3)).astype(int)]
    )
    fig, axes = plt.subplots(2, 3, figsize=(12, 7))
    fig.patch.set_facecolor("#101d31")
    for j, (ax, t) in enumerate(zip(axes.flat, times)):
        obj = cloud[cloud.minute == t].iloc[0] if j > 0 else cloud.iloc[0]
        center = np.array([[obj.x, obj.y]])
        if not j:
            center = flow.transport(center, start, 250, t - start)
        cx, cy = center[0]
        cx = np.clip(cx, -nx + 105, nx - 107)
        cy = np.clip(cy, -ny + 71, ny - 69)
        image = np.load(d / f"scene{t}.npy")
        ax.imshow(
            image.transpose(1, 2, 0),
            extent=(-nx - 1, nx - 1, -ny + 1, ny + 1),
            origin="upper",
        )
        if j:
            mask = np.zeros(ny * nx, dtype=np.uint8)
            mask[obj.pixels] = 1
            ax.contour(
                2 * np.arange(nx) - nx,
                ny - 2 * np.arange(ny),
                mask.reshape(ny, nx),
                [0.5],
                colors=["#ffdc58"],
                linewidths=1,
            )
        if j in [1, 2]:
            mid, vec = project(legs, t, flow)
            for p, v in zip(mid, vec):
                ax.plot(
                    [p[0] - v[0] / 2, p[0] + v[0] / 2],
                    [p[1] - v[1] / 2, p[1] + v[1] / 2],
                    color="white",
                    lw=1.1,
                    linestyle=":",
                )
        ax.set_xlim(cx - 105, cx + 105)
        ax.set_ylim(cy - 70, cy + 70)
        ax.set_xticks([])
        ax.set_yticks([])
        ax.set_title(
            "Before passage"
            if not j
            else ("First detection" if j == 1 else f"+{t - start} minutes"),
            loc="left",
            color="white",
            fontsize=11,
            pad=6,
        )
    fig.text(
        0.04,
        0.942,
        f"GOES-16   /   {pd.Timestamp(day):%d %B %Y}   /   Family {family}",
        color="white",
        size=18,
        weight="bold",
    )
    fig.text(
        0.04,
        0.893,
        "Yellow outlines show the selected cloud. Dotted lines show the wind-adjusted flight path at two early scans.",
        color="#c5d8e9",
        size=11,
    )
    fig.text(
        0.04,
        0.035,
        "Each 210 × 140 km view follows the cloud. Infrared false color. An apparent match does not establish aircraft identity.",
        color="#c5d8e9",
        size=10,
    )
    fig.subplots_adjust(
        left=0.04, right=0.96, top=0.825, bottom=0.09, wspace=0.045, hspace=0.21
    )
    fig.savefig(path, dpi=110)
    plt.close(fig)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("day")
    cli.add_argument("family", type=int)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    draw(args.day, args.family, args.output)
