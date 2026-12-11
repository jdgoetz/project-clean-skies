"""Five-minute track linkage using wind-shifted masks and conservative family IDs."""

import sys
from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy.cluster.hierarchy import DisjointSet
from scipy.ndimage import find_objects, label
from scipy.optimize import linear_sum_assignment
from scipy.spatial import cKDTree
from scipy.spatial.distance import cdist

from frames import minutes
from window_config import cache, nx, ny
from winds import Flow


@dataclass
class Cloud:
    time: int
    xy: np.ndarray
    angle: float
    aspect: float
    span: float
    peak: int
    edge: bool

    @property
    def linear(self):
        return self.aspect >= 3 and self.span >= 18 and self.peak >= 128

    @property
    def center(self):
        return self.xy.mean(axis=0)


def objects(mask, m, threshold):
    components, _ = label(mask >= threshold, np.ones((3, 3)))
    clouds = []
    for i, box in enumerate(find_objects(components), 1):
        y, x = np.where(components[box] == i)
        if len(y) < 5:
            continue
        y += box[0].start
        x += box[1].start
        coords = np.column_stack([2 * x - nx, ny - 2 * y])
        var, axes = np.linalg.eigh(np.cov(coords.T))
        aspect = np.sqrt(var[1] / max(var[0], 1 / 3))
        span = np.ptp(coords @ axes[:, 1])
        angle = np.arctan2(*axes[::-1, 1])
        edge = x.min() <= 1 or y.min() <= 1 or x.max() >= nx - 2 or y.max() >= ny - 2
        clouds.append(
            Cloud(m, coords, angle, aspect, span, int(mask[y, x].max()), edge)
        )
    return clouds


def overlap(predicted, observed, angle, gate):
    a = cKDTree(predicted)
    b = cKDTree(observed.xy)
    x = (a.query(observed.xy)[0] <= gate).mean()
    y = (b.query(predicted)[0] <= gate).mean()
    if max(x, y) < 0.45 or min(x, y) < 0.08:
        return 0
    similarity = abs(np.cos(angle - observed.angle))
    if observed.aspect >= 3 and similarity < 0.80:
        return 0
    return 2 * x * y / (x + y) * (0.65 + 0.35 * similarity)


def links(frames, flow, offset=0, bridge=True):
    paths = []
    families = DisjointSet()
    ambiguous = set()
    for m, clouds in frames.items():
        if not clouds:
            continue
        active = [
            i for i, p in enumerate(paths) if m - p[-1].time <= (10 if bridge else 5)
        ]
        scores = np.zeros((len(active), len(clouds)))
        if active:
            last = [paths[i][-1] for i in active]
            pixels = np.vstack([o.xy for o in last])
            stamps = np.concatenate([np.full(len(o.xy), o.time) for o in last])
            predicted = flow.transport(pixels, stamps, 250, m - stamps)
            predicted[:, 1] += offset
            parts = np.split(predicted, np.cumsum([len(o.xy) for o in last])[:-1])
            dist = cdist([p.mean(axis=0) for p in parts], [o.center for o in clouds])
            for i, prior in enumerate(last):
                gap = m - prior.time
                for j, o in enumerate(clouds):
                    if dist[i, j] > (o.span + prior.span) * 0.65 + 10:
                        continue
                    value = overlap(parts[i], o, prior.angle, 4 if gap == 5 else 6)
                    if value >= 0.28:
                        scores[i, j] = value * (1 if gap == 5 else 0.78)
        owners = {}
        for i, j in zip(*linear_sum_assignment(scores, maximize=True)):
            if scores[i, j] > 0:
                paths[active[i]].append(clouds[j])
                owners[j] = active[i]
        for j, o in enumerate(clouds):
            if j not in owners:
                owners[j] = len(paths)
                families.add(len(paths))
                paths.append([o])
        # Group plausible splits and merges. Only one primary chain can count per family.
        for i, j in zip(*np.where(scores > 0)):
            if owners[j] != active[i]:
                families.merge(owners[j], active[i])
                ambiguous.update([owners[j], active[i]])
    return paths, families, ambiguous


def representatives(paths, families, ambiguous):
    for ids in sorted(families.subsets(), key=min):
        eligible = []
        for i in ids:
            p = paths[i]
            if len(p) < 3 or not any(o.linear for o in p[:2]):
                continue
            if sum(o.peak >= 128 for o in p[:3]) < 2:
                continue
            eligible.append(i)
        if not eligible:
            continue
        best = min(
            eligible,
            key=lambda i: (paths[i][2].time, -sum(len(o.xy) for o in paths[i][:3]), i),
        )
        yield min(ids), paths[best], bool(ids & ambiguous), len(ids)


def describe(day, family, p, complexity, size):
    stamps = np.array([o.time for o in p])
    start, end = p[0], p[-1]
    duration = end.time - start.time
    return {
        "date": day,
        "family": family,
        "branches": size,
        "branched": complexity,
        "start": start.time,
        "end": end.time,
        "landmark": p[2].time,
        "duration": duration,
        "observations": len(p),
        "gaps": int((np.diff(stamps) > 5).sum()),
        "left": start.time == minutes[0] or start.edge,
        "censored": end.time >= minutes[-1] - 5 or end.edge,
        "area_h": np.trapezoid([4 * len(o.xy) for o in p], x=stamps / 60),
        "initial_length": start.span,
        "peak": max(o.peak for o in p),
        "width": 4 * len(start.xy) / max(start.span, 2),
        "x": start.center[0],
        "y": start.center[1],
    }


def process(day):
    d = cache / day
    flow = Flow(day)
    masks = {m: np.load(d / f"mask{m}.npy") for m in minutes}
    frame_table = []
    stats = []
    for threshold, offset, bridge, variant in [
        (39, 0, True, "primary"),
        (39, 0, False, "no_gaps"),
        (128, 0, True, "strict"),
        (39, 35, True, "shift_north"),
        (39, -35, True, "shift_south"),
    ]:
        frames = {m: objects(mask, m, threshold) for m, mask in masks.items()}
        paths, families, ambiguous = links(frames, flow, offset, bridge)
        rows = []
        for family, chain, branched, size in representatives(
            paths, families, ambiguous
        ):
            rows.append(describe(day, family, chain, branched, size))
            if variant == "primary":
                for o in chain:
                    frame_table.append(
                        {
                            "date": day,
                            "family": family,
                            "minute": o.time,
                            "x": o.center[0],
                            "y": o.center[1],
                            "angle": o.angle,
                            "length": o.span,
                            "aspect": o.aspect,
                            "area": 4 * len(o.xy),
                            "score": o.peak / 255,
                            "pixels": (
                                (ny - o.xy[:, 1]) // 2 * nx + (o.xy[:, 0] + nx) // 2
                            ).astype("int32"),
                        }
                    )
        df = pd.DataFrame(
            rows,
            columns=[
                "date",
                "family",
                "branches",
                "branched",
                "start",
                "end",
                "landmark",
                "duration",
                "observations",
                "gaps",
                "left",
                "censored",
                "area_h",
                "initial_length",
                "peak",
                "width",
                "x",
                "y",
            ],
        )
        if variant == "primary":
            df.to_csv(d / "families.csv", index=False)
        stats.append(
            {
                "date": day,
                "variant": variant,
                "frames": len(frames),
                "components": sum(map(len, frames.values())),
                "chains": len(paths),
                "families": len(rows),
                "clean": sum(not r["branched"] for r in rows),
                "hour": sum(r["duration"] >= 60 for r in rows),
                "minutes": sum(r["duration"] for r in rows),
            }
        )
    pd.DataFrame(
        frame_table,
        columns=[
            "date",
            "family",
            "minute",
            "x",
            "y",
            "angle",
            "length",
            "aspect",
            "area",
            "score",
            "pixels",
        ],
    ).to_parquet(d / "linked.pq", index=False)
    pd.DataFrame(stats).to_csv(d / "linkage.csv", index=False)
    print(pd.DataFrame(stats).to_string(index=False), flush=True)


if __name__ == "__main__":
    for date in sys.argv[1:]:
        process(date)
