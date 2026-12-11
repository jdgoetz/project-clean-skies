"""Evaluate each retained match at the third scan and before the aircraft arrived."""

import sys

import numpy as np
import pandas as pd
from scipy.spatial import cKDTree

from associate import pressure, project
from frames import minutes
from window_config import cache, nx, ny, wide
from winds import Flow


def pixels(frame, shift):
    x = frame.pixels
    return np.column_stack([2 * (x % nx) - nx, ny - 2 * (x // nx)]) + shift


def check(day):
    d = cache / day
    flow = Flow(day)
    legs = pd.read_parquet(d / "legs.pq")
    frames = pd.read_parquet(d / "linked.pq")
    matches = pd.read_csv(d / "association.csv")
    matches = matches[matches.retained.eq(True)].copy()
    masks = {}
    results = []
    group = legs.groupby("flight")
    for r in matches.itertuples():
        early = frames[frames.family == r.family].sort_values("minute").iloc[:3]
        first, _, third = early.itertuples()
        shift = r.offset * np.array([-np.sin(first.angle), np.cos(first.angle)])
        df = group.get_group(r.flight)
        df = df[df.time.between(first.minute - 35, first.minute - 3)]
        # Independently measure the fraction of third-frame pixels near the flight.
        mid, vec = project(df, third.minute, flow)
        trace = (
            mid[:, None, :]
            + np.linspace(-0.5, 0.5, 17)[None, :, None] * vec[:, None, :]
        ).reshape(-1, 2)
        dist = cKDTree(trace).query(pixels(third, shift))[0]
        third_cover = (dist <= 6).mean()
        # Inspect a frame before the earliest nearby emitting leg.
        mid, vec = project(df, first.minute, flow)
        near = cKDTree(pixels(first, shift)).query(mid)[0] <= 17
        if not near.any():
            raise ValueError("no nearby aircraft leg")
        prior = int(5 * np.floor((df.time.values[near].min() - 2) / 5))
        before = np.nan
        if prior >= minutes[0]:
            if prior not in masks:
                y, x = np.where(np.load(d / f"mask{prior}.npy") >= 39)
                masks[prior] = cKDTree(np.column_stack([2 * x - nx, ny - 2 * y]))
            xy = pixels(first, shift)
            p = pressure(df.feet.values[near].mean())
            dt = (prior - first.minute) / 3
            for i in range(3):
                xy = flow.transport(xy, first.minute + i * dt, p, dt)
            if (np.abs(xy) < [nx - 6, ny - 6]).all():
                before = (masks[prior].query(xy)[0] <= 4).mean()
        results.append([third_cover, before, prior])
    matches[["third_cover", "before", "prior_minute"]] = np.asarray(results).reshape(
        -1, 3
    )
    matches["verified_rule"] = (
        (matches.third_cover >= 0.5)
        & (matches.before <= 0.15)
        & (matches.support >= 0.70)
        & (matches.coverage >= 0.7)
        & (matches.runner_up <= 0.50)
    )
    if wide:
        matches["verified_rule"] &= matches.prior_minute >= -5
    matches.to_csv(d / "screened.csv", index=False)
    print(
        day,
        matches.groupby("offset").agg(
            {"family": "size", "before": "count", "verified_rule": "sum"}
        ),
        flush=True,
    )


if __name__ == "__main__":
    for day in sys.argv[1:]:
        check(day)
