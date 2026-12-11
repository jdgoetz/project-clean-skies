"""Complementary 363-date FL340 formation test using the archived cell benchmark."""

import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime

import eccodes as ec
import numpy as np
import pandas as pd
import requests
from acquire import cache, get
from model import fraction, out
from scipy.ndimage import map_coordinates
from scipy.optimize import minimize
from segments import sac
from threadpoolctl import threadpool_limits


def get_fields(day):
    folder = cache / day
    folder.mkdir(parents=True, exist_ok=True)
    file = folder / "level250.npz"
    if file.exists():
        return
    url = f"https://noaa-gfs-bdp-pds.s3.amazonaws.com/gfs.{day}/12/atmos/gfs.t12z.pgrb2.0p50.f006"
    try:
        if (folder / "wind.grib").exists():
            raw = (folder / "wind.grib").read_bytes()
            stamp = (folder / "gfs.txt").read_text().rsplit(" ", 1)[0]
        else:
            records = [l.split(":") for l in get(url + ".idx").text.splitlines()]
            ids = [
                i
                for i, l in enumerate(records)
                if l[4] == "250 mb" and l[3] in ("TMP", "SPFH")
            ]
            span = f"{records[min(ids)][1]}-{int(records[max(ids) + 1][1]) - 1}"
            r = get(url + "?slice=" + span, span)
            dt = datetime.strptime(day, "%Y%m%d").replace(
                tzinfo=UTC, hour=17, minute=30
            )
            stamp = parsedate_to_datetime(r.headers["Last-Modified"])
            if stamp >= dt:
                raise ValueError("Archive timestamp exceeds cutoff")
            raw = r.content
        fields = {}
        offset = 0
        while offset < len(raw):
            size = int.from_bytes(raw[offset + 8 : offset + 16], "big")
            assert size > 0 and raw[offset : offset + 4] == b"GRIB"
            g = ec.codes_new_from_message(raw[offset : offset + size])
            offset += size
            try:
                key = ec.codes_get(g, "shortName")
                if key not in ("q", "t") or ec.codes_get(g, "level") != 250:
                    continue
                assert (
                    ec.codes_get(g, "validityDate") == int(day)
                    and ec.codes_get(g, "dataTime") == 1200
                )
                assert ec.codes_get(g, "validityTime") == 1800
                fields[key] = (
                    ec.codes_get_values(g)
                    .reshape(361, 720)[78:144, 445:600]
                    .astype("float32")
                )
            finally:
                ec.codes_release(g)
        assert set(fields) == {"t", "q"}
        np.savez_compressed(file, **fields, stamp=str(stamp))
    except (
        requests.RequestException,
        OSError,
        ValueError,
        KeyError,
        IndexError,
    ) as exc:
        print("Missing", day, repr(exc), flush=True)


def features(df):
    with np.load(cache / df.date.iloc[0] / "level250.npz") as f:
        coords = [(90 - df.lat.values) * 2 - 78, (df.lng.values % 360) * 2 - 445]
        t, q = [
            map_coordinates(f[k], coords, order=1, mode="constant", cval=np.nan)
            for k in ("t", "q")
        ]
    assert np.isfinite(t + q).all()
    e = 25000 * q / (0.622 + 0.378 * q)
    df["margin"] = sac(t, 25000, e, 0.37)
    df["rhi"] = (
        100 * e / np.exp(9.550426 - 5723.265 / t + 3.53068 * np.log(t) - 0.00728332 * t)
    )
    return df


def loss(b, xt, kt, yt):
    values = xt @ b
    mu = kt * np.exp(values)
    return (mu.sum() - yt @ values) / yt.sum(), (xt.T @ (mu - yt)) / yt.sum()


def adjusted(df, extra):
    # Model expected positive-cell area, weighting exposure by traffic. Scores are per km.
    z = np.log(np.maximum(df.upwind.values, 1e-6))
    cols = [np.ones(len(df)), (z + 4) / 2]
    if "margin" in extra:
        cols.extend([df.margin.values / 5, np.maximum(df.margin.values, 0) / 5])
    if "rhi" in extra:
        cols.append((df.rhi.values - 70) / 30)
    x = np.column_stack(cols)
    y, km = df.positive_cell_area_weight.values, df.traffic_km.values
    folds = (df.date.str[4:6].astype(int).values - 1) // 2
    score = np.empty(len(x))
    for fold in range(6):
        hold = folds == fold
        xt, kt, yt = x[~hold], km[~hold], y[~hold]

        fit = minimize(
            loss,
            [-8, 1] + [0] * len(cols[2:]),
            args=(xt, kt, yt),
            method="L-BFGS-B",
            jac=True,
        )
        assert fit.success
        score[hold] = x[hold] @ fit.x
    return score


def evaluate(df):
    df["week"] = (pd.to_datetime(df.date).dt.dayofyear - 1) // 7
    km, area, matched = [
        df[k].values
        for k in ["traffic_km", "positive_cell_area_weight", "attributed_km"]
    ]
    rows = []
    for key in ["upwind", "refit", "margin", "rhi", "margin+rhi"]:
        scores = df.upwind.values if key == "upwind" else adjusted(df, key)
        chosen = fraction(scores, km)
        rows.append(
            {
                "model": key,
                "dates": df.date.nunique(),
                "flagged": chosen @ km / km.sum(),
                "area": 100 * (chosen @ area) / area.sum(),
                "matched": 100 * (chosen @ matched) / matched.sum(),
            }
        )
        np.save(cache / f"pred_{key}.npy", scores)
    report = pd.DataFrame(rows)
    report.to_csv(out / "formation.csv", index=False)
    print(report)
    bins = pd.cut(df.margin, [-np.inf, -8, -4, 0, 4, np.inf], right=False)
    groups = df.groupby(bins, observed=True)[
        ["traffic_km", "positive_cell_area_weight", "attributed_km"]
    ].sum()
    groups["relative_area_yield"] = (groups.positive_cell_area_weight / area.sum()) / (
        groups.traffic_km / km.sum()
    )
    groups.to_csv(out / "formation_groups.csv")
    print(groups.to_string())
    df[["week", "traffic_km", "positive_cell_area_weight", "attributed_km"]].to_parquet(
        cache / "annual.pq", index=False
    )


if __name__ == "__main__":
    df = pd.read_parquet(
        sys.argv[1],
        columns=[
            "date",
            "lat",
            "lng",
            "traffic_km",
            "positive_cell_area_weight",
            "attributed_km",
            "upwind",
        ],
    )
    with ThreadPoolExecutor(9) as pool:
        for i, _ in enumerate(pool.map(get_fields, sorted(df.date.unique()))):
            if i % 50 == 0:
                print(i, flush=True)
    missing = [d for d in df.date.unique() if not (cache / d / "level250.npz").exists()]
    if missing:
        raise RuntimeError(f"Retry failed downloads for {missing}")
    with threadpool_limits(limits=1):
        evaluate(
            pd.concat(
                [
                    features(z.copy())
                    for d, z in df.groupby("date")
                    if (cache / d / "level250.npz").exists()
                ],
                ignore_index=True,
            )
        )
