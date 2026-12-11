"""Match successive cloud footprints to aircraft, with symmetric displacement controls."""

import sys

import numpy as np
import pandas as pd
from scipy.spatial import cKDTree

from segments import sac
from window_config import cache, nx, ny
from winds import Flow


def pressure(feet):
    return 1013.25 * (1 - 0.3048 * feet / 44330.77) ** 5.25588


def project(df, m, flow):
    xy = df[["x", "y"]].to_numpy()
    vector = df[["dx", "dy"]].to_numpy()
    p = pressure(df.feet.to_numpy())
    coords = np.vstack([xy - vector / 2, xy + vector / 2])
    t = np.r_[df.time - df.seconds / 120, df.time + df.seconds / 120]
    dt = (m - t) / 3
    for i in range(3):
        coords = flow.transport(coords, t + i * dt, np.tile(p, 2), dt)
    a, b = np.split(coords, 2)
    return (a + b) / 2, b - a


def support(row, df, mid, vec, offset):
    pix = row.pixels
    xy = np.column_stack((2 * (pix % nx) - nx, ny - 2 * (pix // nx)))
    axis = np.array([np.cos(row.angle), np.sin(row.angle)])
    xy = xy + offset * np.array([-np.sin(row.heading), np.cos(row.heading)])
    length = np.linalg.norm(vec, axis=1)
    unit = vec / np.maximum(length, 1e-6)[:, None]
    ok = np.abs(unit @ axis) >= np.cos(np.pi / 6)
    if not ok.any():
        return {}
    pairs = cKDTree(xy).sparse_distance_matrix(
        cKDTree(mid[ok]), 17, output_type="ndarray"
    )
    a, b = pairs["i"], np.flatnonzero(ok)[pairs["j"]]
    delta = xy[a] - mid[b]
    along = (delta * unit[b]).sum(axis=1)
    dist = np.linalg.norm(
        delta - np.clip(along, -length[b] / 2, length[b] / 2)[:, None] * unit[b], axis=1
    )
    inside = dist <= 6
    a, b, dist = a[inside], b[inside], dist[inside]
    flights = df.flight.values[b]
    out = {}
    for flight in np.unique(flights):
        sel = flights == flight
        ids = np.unique(b[sel])
        if len(ids) < 2:
            continue
        residual = np.full(len(xy), np.inf)
        np.minimum.at(residual, a[sel], dist[sel])
        coverage = np.isfinite(residual).mean()
        if coverage >= 0.35:
            out[flight] = (
                np.exp(-0.5 * (residual / 4) ** 2).mean(),
                coverage,
                df.index.values[ids],
            )
    return out


def choose(first, second):
    candidates = []
    for flight in sorted(first.keys() & second.keys()):
        a, b = first[flight], second[flight]
        shared = np.intersect1d(a[2], b[2])
        if len(shared) < 2:
            continue
        candidates.append((np.sqrt(a[0] * b[0]), flight, min(a[1], b[1]), shared))
    if not candidates:
        return None
    candidates.sort(key=lambda x: x[0], reverse=True)
    score, flight, coverage, ids = candidates[0]
    ratio = candidates[1][0] / score if len(candidates) > 1 else 0.0
    return {
        "flight": flight,
        "support": score,
        "coverage": coverage,
        "runner_up": ratio,
        "distinct_legs": len(ids),
        "passes": score >= 0.35 and ratio < 0.75,
        "ids": ids,
    }


def features(df, flow):
    xy = df[["x", "y"]].values
    m = df.time.values
    p = pressure(df.feet.values)
    t, q, ice, w = flow.sample(xy, m, p, ["t", "q", "icmr", "w"])
    e = p * 100 * q / (0.622 + 0.378 * q)
    rhi = (
        100 * e / np.exp(9.550426 - 5723.265 / t + 3.53068 * np.log(t) - 0.00728332 * t)
    )
    u, v = flow.sample(xy, m, 200, ["u", "v"])
    u1, v1 = flow.sample(xy, m, 300, ["u", "v"])
    return {
        "altitude": df.feet.mean(),
        "temperature": t.mean(),
        "rhi": rhi.mean(),
        "margin": sac(t, p * 100, e, 0.37).mean(),
        "cloud_ice": ice.mean(),
        "omega": w.mean(),
        "wind_difference": np.hypot(u1 - u, v1 - v).mean(),
    }


def unique(data):
    data = data.sort_values(["support", "family"], ascending=[False, True]).copy()
    data["retained"] = False
    # A stronger but ambiguous alternative cannot exclude an eligible match.
    if len(data):
        data.loc[data.passes, "retained"] = ~data[data.passes].duplicated(
            ["offset", "flight"]
        )
    return data


def match(day):
    d = cache / day
    flow = Flow(day)
    df = pd.read_parquet(d / "legs.pq").sort_values("time")
    frames = pd.read_parquet(d / "linked.pq")
    output = []
    offsets = [0, -35, 35]
    if len(frames):
        first = frames.groupby("family").head(2).copy()
        first["start"] = first.groupby("family").minute.transform("min")
        first["heading"] = first.groupby("family").angle.transform("first")
        pair = {}
        for m, rows in first.groupby("minute"):
            # Preselect only legs close enough to reach one of the two initial masks.
            subset = df[df.time.between(m - 45, m - 3)]
            tree = cKDTree(subset[["x", "y"]].values)
            index = tree.query_ball_point(
                rows[["x", "y"]].values, rows.length.to_numpy() + 320
            )
            positions = np.unique(
                np.concatenate([np.asarray(t, dtype=int) for t in index])
            )
            local = subset.iloc[positions]
            mid, vec = project(local, m, flow)
            tree = cKDTree(mid)
            for row in rows.itertuples():
                ix = np.asarray(
                    tree.query_ball_point([row.x, row.y], row.length + 60), dtype=int
                )
                ages = row.start - local.time.values[ix]
                ix = ix[(ages >= 3) & (ages <= 35)]
                for shift in offsets:
                    key = row.family, shift
                    hit = support(row, local.iloc[ix], mid[ix], vec[ix], shift)
                    if row.minute == row.start:
                        pair[key] = hit
                        continue
                    best = choose(pair.pop(key), hit)
                    if best is not None:
                        legs = df.loc[best.pop("ids")]
                        output.append(
                            dict(
                                date=day,
                                family=row.family,
                                offset=shift,
                                lag=row.start - legs.time.mean(),
                                **best,
                                **features(legs, flow),
                            )
                        )
    matches = (
        pd.DataFrame(output)
        if output
        else pd.DataFrame(
            columns=[
                "date",
                "family",
                "offset",
                "flight",
                "passes",
                "support",
                "coverage",
                "runner_up",
                "distinct_legs",
                "lag",
                "altitude",
                "temperature",
                "rhi",
                "margin",
                "cloud_ice",
                "omega",
                "wind_difference",
            ]
        )
    )
    matches = unique(matches)
    matches.to_csv(d / "association.csv", index=False)
    rows = []
    for offset in offsets:
        block = matches[matches.offset == offset]
        rows.append(
            {
                "date": day,
                "offset": offset,
                "legs": len(df),
                "aircraft": df.flight.nunique(),
                "paired": len(block),
                "passed": int(block.passes.sum()),
                "retained": int(block.retained.sum()),
            }
        )
    counts = pd.DataFrame(rows)
    counts.to_csv(d / "matches.csv", index=False)
    print(counts.to_string(index=False), flush=True)


if __name__ == "__main__":
    for date in sys.argv[1:]:
        match(date)
