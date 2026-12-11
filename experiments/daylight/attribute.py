"""Track-aligned pixel attribution, including shifted-path controls."""

import numpy as np
import pandas as pd
from acquire import ages, cache, days
from geometry import nx, ny
from scipy.ndimage import find_objects, label
from scipy.spatial import cKDTree


def lines(scores, cutoff):
    labels, _n = label(scores >= cutoff, np.ones((3, 3)))
    pixels = []
    for number, box in enumerate(find_objects(labels), 1):
        r, c = np.where(labels[box] == number)
        if len(r) < 5:
            continue
        coords = np.column_stack(
            [2 * (c + box[1].start) - nx, ny - 2 * (r + box[0].start)]
        )
        var, axes = np.linalg.eigh(np.cov(coords.T))
        if var[1] < 9 * max(var[0], 1 / 3):
            continue
        angle = np.arctan2(*axes[::-1, 1])
        pixels.append(np.column_stack([coords, np.full(len(r), angle)]))
    if not pixels:
        return np.empty((0, 3))
    return np.vstack(pixels)


def assign(df, age, pixels, offset):
    # Nearest compatible piece of flight path wins each 4 km² pixel at most once.
    alloc = np.zeros(len(df))
    if not len(pixels):
        return alloc
    angle = df[f"angle{age}"].values
    direction = np.column_stack([np.cos(angle), np.sin(angle)])
    perpendicular = np.column_stack([-np.sin(angle), np.cos(angle)])
    centers = df[[f"x{age}", f"y{age}"]].values + perpendicular * offset
    pairs = cKDTree(pixels[:, :2]).sparse_distance_matrix(
        cKDTree(centers), 13, output_type="ndarray"
    )
    p, s = pairs["i"], pairs["j"]
    delta = pixels[p, :2] - centers[s]
    lateral = np.abs((delta * perpendicular[s]).sum(axis=1))
    along = np.abs((delta * direction[s]).sum(axis=1))
    ok = (
        (np.abs(np.cos(pixels[p, 2] - angle[s])) >= np.cos(np.pi / 6))
        & (lateral <= 6)
        & (along <= df.km.values[s] / 2 + 1)
    )
    i = np.flatnonzero(ok)
    rank = i[np.lexsort((along[i], lateral[i], p[i]))]
    best = rank[np.unique(p[rank], return_index=True)[1]]
    np.add.at(alloc, s[best], 4.0)
    assert alloc.sum() <= 4 * len(pixels)
    return alloc


def process(folder):
    df = pd.read_parquet(folder / "segments.pq")
    masks = {a: np.load(folder / f"mask{a}.npy") for a in ages}
    out = df.drop(columns=[f"{v}{a}" for a in ages for v in ["x", "y", "angle"]])
    for cut, prefix, shifts in [(39, "", [0, 35, -35]), (128, "strict_", [0])]:
        objects = {age: lines(scores, cut) for age, scores in masks.items()}
        for shift in shifts:
            name = prefix + {0: "", 35: "left_", -35: "right_"}[shift]
            aligned = np.stack([assign(df, a, objects[a], shift) for a in ages], axis=1)
            pre = aligned[:, 0] > 0
            area = aligned[:, 1:].copy()
            area[pre] = 0
            # Horizon measured from the first post-passage scan to the last.
            integral = np.trapezoid(area, x=np.array(ages[1:]) / 60, axis=1)
            out[name + "area_h"] = integral
            out[name + "repeat_h"] = integral * ((area > 0).sum(axis=1) >= 2)
            out[name + "first_repeat_h"] = (
                integral * ((area > 0).sum(axis=1) >= 2) * (area[:, 0] > 0)
            )
            out[name + "initial_count"] = (area[:, 0] > 0).astype(int)
            out[name + "continuous70"] = (area[:, :4] > 0).all(axis=1).astype(int)
            if name == "":
                out["pre"] = pre
                for a, col in zip(ages[1:], area.T):
                    out[f"a{a}"] = col
    return out


if __name__ == "__main__":
    parts = []
    for day in days:
        folder = cache / day
        if not all((folder / f"mask{a}.npy").exists() for a in ages):
            print("incomplete", day)
            continue
        part = process(folder)
        parts.append(part)
        print(
            day,
            len(part),
            part.area_h.sum(),
            part.repeat_h.sum(),
            part.left_area_h.sum(),
            flush=True,
        )
    pd.concat(parts, ignore_index=True).to_parquet("pilot.parquet", index=False)
