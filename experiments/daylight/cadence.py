"""Hold qualified seeds fixed and compare five- and twenty-minute tracking."""

import sys

import numpy as np
import pandas as pd

from link_masks import objects, overlap
from track_survival import assemble, out
from window_config import cache, minutes
from winds import Flow


def follow(seed, frames, flow, step, gate, bridge, linear):
    last = seed
    for m in range(seed.time + step, seed.time + 61, step):
        if last.edge:
            return last.time - seed.time
        xy = last.xy
        for t in range(last.time, m, 5):
            xy = flow.transport(xy, t, 250, 5)
        center = xy.mean(axis=0)
        best = None
        score = 0.28
        for obj in frames[m]:
            if linear and obj.aspect < 3:
                continue
            if np.linalg.norm(center - obj.center) > (obj.span + last.span) * 0.65 + 10:
                continue
            s = overlap(xy, obj, last.angle, gate)
            if s >= score:
                best, score = obj, s
        if best is None:
            if not bridge or m - last.time > step:
                break
        else:
            last = best
    return last.time - seed.time


def assess(day):
    flow = Flow(day)
    frames = {m: objects(np.load(cache / day / f"mask{m}.npy"), m, 39) for m in minutes}
    a = assemble(day)
    if a.empty:
        return []
    a = a[(~a.left) & (a.landmark <= minutes[-1] - 60)]
    obs = pd.read_parquet(cache / day / "linked.pq")
    rows = []
    for r in a.itertuples():
        anchor = obs[(obs.family == r.family) & (obs.minute == r.landmark)].iloc[0]
        seed = next(
            o for o in frames[r.landmark] if np.allclose(o.center, [anchor.x, anchor.y])
        )
        for name, step, gate, bridge, linear in [
            ("20 min", 20, 4, False, False),
            ("20 min relaxed", 20, 8, False, False),
            ("5 min", 5, 4, False, False),
            ("5 min bridge", 5, 4, True, False),
            ("5 min linear", 5, 4, True, True),
        ]:
            dt = follow(seed, frames, flow, step, gate, bridge, linear)
            rows.append(
                {
                    "date": day,
                    "family": r.family,
                    "paired": r.paired,
                    "screened": r.screened,
                    "variant": name,
                    "at20": dt >= 20,
                    "at40": dt >= 40,
                    "at60": dt >= 60,
                }
            )
    return rows


def run(days):
    rows = []
    for day in days:
        dest = cache / day / "cadence.csv"
        if not dest.exists():
            pd.DataFrame(
                assess(day),
                columns=[
                    "date",
                    "family",
                    "paired",
                    "screened",
                    "variant",
                    "at20",
                    "at40",
                    "at60",
                ],
            ).to_csv(dest, index=False)
        rows.append(pd.read_csv(dest))
    a = pd.concat(rows, ignore_index=True)
    tables = []
    for name, b in [
        ("all", a),
        ("paired", a[a.paired.eq(True)]),
        ("screened", a[a.screened.eq(True)]),
    ]:
        result = (
            b.groupby(["date", "variant"])
            .agg(
                seeds=("family", "size"),
                at20=("at20", "sum"),
                at40=("at40", "sum"),
                at60=("at60", "sum"),
            )
            .reset_index()
        )
        result["cohort"] = name
        tables.append(result)
    result = pd.concat(tables, ignore_index=True)
    result.to_csv(out / "cadence.csv", index=False)
    print(
        result.groupby(["cohort", "variant"])[["seeds", "at20", "at40", "at60"]].sum()
    )


if __name__ == "__main__":
    run(sorted(set(sys.argv[1:])))
