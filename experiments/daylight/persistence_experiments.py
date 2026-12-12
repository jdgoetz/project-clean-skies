"""Date-blocked nowcast tests. Run after extracting the 675-scan data archive."""

import numpy as np
import pandas as pd
from pyproj import Proj
from scipy.ndimage import map_coordinates
from sklearn.ensemble import GradientBoostingClassifier, GradientBoostingRegressor
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from early_persistence import FEATURES, KEY, ROOT, TEST, features

WEATHER = ["temp", "humidity", "shear", "omega", "ice"]
SEED = 1107


def weather(d):
    grid = Proj("+proj=laea +lat_0=39 +lon_0=-84 +datum=WGS84 +units=km")
    parts = []
    for day, g in d.groupby("date"):
        lon, lat = grid(g.x.values, g.y.values, inverse=True)
        coords = [
            np.clip((g.minute.values + 7.6) / 180, 0, 2),
            (90 - lat) * 2 - 70,
            (lon % 360) * 2 - 496,
        ]
        files = []
        for h in [6, 9, 12]:
            with np.load(f"cache/{day}/fields{h}.npz") as f:
                files.append(dict(f))

        def sample(key, level=1, files=files, coords=coords):
            return map_coordinates(
                np.stack([f[key][level] for f in files]),
                coords,
                order=1,
                mode="nearest",
            )

        t, q = sample("t"), sample("q")
        e = 25000 * q / (0.622 + 0.378 * q)
        rh = (
            100
            * e
            / np.exp(9.550426 - 5723.265 / t + 3.53068 * np.log(t) - 0.00728332 * t)
        )
        shear = np.hypot(
            sample("u", 0) - sample("u", 2), sample("v", 0) - sample("v", 2)
        )
        parts.append(
            g.assign(
                temp=t,
                humidity=rh,
                shear=shear,
                omega=sample("w"),
                ice=np.log1p(1e6 * sample("icmr")),
            )
        )
    return pd.concat(parts, ignore_index=True)


def snapshots(obs, tracks):
    obs = obs.sort_values(KEY + ["minute"]).copy()
    groups = obs.groupby(KEY)
    obs["age"] = obs.minute - groups.minute.transform("min")
    obs["number"] = groups.cumcount() + 1
    obs["accrued"] = (
        (obs.area + groups.area.shift()) * groups.minute.diff() / 120
    ).fillna(0)
    obs["accrued"] = groups.accrued.cumsum()
    first = obs[obs.number == 1].set_index(KEY)
    d = obs[obs.number.ge(3) & obs.age.lt(60)].copy()
    d = d.merge(
        first[["length", "area", "score"]].add_prefix("first_"),
        on=KEY,
        validate="many_to_one",
    )
    d["elapsed"] = d.age
    d["log_area"] = np.log1p(d.area)
    d["log_length_3"] = np.log1p(d.length)
    d["log_aspect"] = np.log1p(d.aspect)
    scores = groups.score.cumsum() / obs.number
    d["confidence"] = scores.loc[obs.number.ge(3) & obs.age.lt(60)].values
    d["area_growth"] = (d.log_area - np.log1p(d.first_area)) * 10 / d.age
    d["length_growth"] = (d.log_length_3 - np.log1p(d.first_length)) * 10 / d.age
    d["confidence_change"] = (d.score - d.first_score) * 10 / d.age
    a = d[d.number == 3].set_index(KEY)[FEATURES].sort_index()
    np.testing.assert_allclose(a, features(obs).sort_index())
    d = d.merge(
        tracks[KEY + ["left", "duration", "censored", "screened", "area_h"]],
        on=KEY,
        validate="many_to_one",
    )
    d = d[~d.left].copy()
    d["target"] = (d.duration >= 60).astype(int)
    d["known"] = ~d.censored | d.duration.ge(60)
    d["remaining"] = (d.area_h - d.accrued).clip(lower=0)
    return weather(d)


def logistic(c=0.1):
    return make_pipeline(StandardScaler(), LogisticRegression(C=c, max_iter=1000))


def hazard_model(train, cols):
    # Each observed state forecasts subsequent loss up to age 60.
    # Right-censored states contribute only completed intervals.
    train = train.copy()
    train["stop"] = np.minimum(60, train.duration + 5 * (~train.censored).astype(int))
    n = ((train.stop - train.age) // 5).to_numpy(int)
    i = np.repeat(np.arange(len(train)), n)
    blocks = train.iloc[i].copy()
    blocks["time"] = blocks.age + 5 * (
        np.arange(len(i)) - np.repeat(np.cumsum(n) - n, n) + 1
    )
    loss = (blocks.time > blocks.duration).astype(int)
    assert not (blocks.censored & (loss == 1)).any()
    blocks["ahead"] = blocks.time - blocks.age
    return logistic(0.05).fit(blocks[cols + ["time", "ahead"]], loss)


def survival(model, test, cols):
    n = ((60 - test.age) // 5).to_numpy(int)
    i = np.repeat(np.arange(len(test)), n)
    a = test.iloc[i].copy()
    a["ahead"] = 5 * (np.arange(len(i)) - np.repeat(np.cumsum(n) - n, n) + 1)
    a["time"] = a.age + a.ahead
    p = model.predict_proba(a[cols + ["time", "ahead"]])[:, 0]
    return np.multiply.reduceat(p, np.cumsum(n) - n)


def run_fold(data, held):
    train = data[~data.date.isin(held)]
    test = data[data.date.isin(held) & data.screened]
    assert set(train.date).isdisjoint(test.date)
    t = train[train.number == 3]
    known = t[t.known]
    b = test[(test.number == 3) & test.known].copy()
    b["frequency"] = known.target.mean()
    for name, model, cols in [
        ("logistic", logistic(), FEATURES),
        (
            "boost",
            GradientBoostingClassifier(
                n_estimators=60,
                learning_rate=0.045,
                max_depth=2,
                min_samples_leaf=18,
                random_state=SEED,
            ),
            FEATURES,
        ),
        ("logistic_weather", logistic(), FEATURES + WEATHER),
        (
            "boost_weather",
            GradientBoostingClassifier(
                n_estimators=60,
                learning_rate=0.045,
                max_depth=2,
                min_samples_leaf=18,
                random_state=SEED,
            ),
            FEATURES + WEATHER,
        ),
    ]:
        model.fit(known[cols], known.target)
        b[name] = model.predict_proba(b[cols])[:, 1]
    latest = test[test.age.eq(30) & test.known].copy()
    tr30 = train[train.age.eq(30) & train.known]
    latest["frequency"] = tr30.target.mean()
    latest["logistic"] = (
        logistic()
        .fit(tr30[FEATURES], tr30.target)
        .predict_proba(latest[FEATURES])[:, 1]
        if len(latest)
        else np.nan
    )
    for name, cols in [("hazard", FEATURES), ("hazard_weather", FEATURES + WEATHER)]:
        model = hazard_model(train, cols)
        b[name] = survival(model, b, cols)
        if len(latest):
            latest[name] = survival(model, latest, cols)
    cols = FEATURES + WEATHER
    if len(latest):
        latest["logistic_weather"] = (
            logistic().fit(tr30[cols], tr30.target).predict_proba(latest[cols])[:, 1]
        )
    else:
        latest["logistic_weather"] = np.nan
    latest = latest.merge(
        b[KEY + ["hazard", "logistic", "logistic_weather"]].rename(
            columns={
                "hazard": "early_hazard",
                "logistic": "early_logistic",
                "logistic_weather": "early_logistic_weather",
            }
        ),
        on=KEY,
        validate="one_to_one",
    )
    # Predict total observed area-hours directly. Exclude right-censored cases.
    complete = t[~t.censored]
    a = test[(test.number == 3) & ~test.censored].copy()
    a["size"] = a.area
    a["constant"] = complete.area_h.mean()
    a["scaled_size"] = a.area * complete.area_h.sum() / complete.area.sum()
    for name, model, cols in [
        ("ridge", make_pipeline(StandardScaler(), Ridge(alpha=20)), FEATURES),
        (
            "ridge_weather",
            make_pipeline(StandardScaler(), Ridge(alpha=20)),
            FEATURES + WEATHER,
        ),
        (
            "trees",
            GradientBoostingRegressor(
                n_estimators=60,
                learning_rate=0.045,
                max_depth=2,
                min_samples_leaf=18,
                random_state=SEED,
            ),
            FEATURES,
        ),
        (
            "trees_weather",
            GradientBoostingRegressor(
                n_estimators=60,
                learning_rate=0.045,
                max_depth=2,
                min_samples_leaf=18,
                random_state=SEED,
            ),
            FEATURES + WEATHER,
        ),
    ]:
        model.fit(complete[cols], np.log1p(complete.area_h))
        smear = np.mean((1 + complete.area_h) / np.exp(model.predict(complete[cols])))
        a[name] = np.maximum(a.accrued, smear * np.exp(model.predict(a[cols])) - 1)
    return b, latest, a


def capture(y, p):
    # Fractional top decile with equal shares for ties at the cutoff.
    budget = len(y) * 0.1
    cut = np.sort(p)[-int(np.ceil(budget))]
    above = p > cut
    weights = (
        above.astype(float) + (p == cut) * (budget - above.sum()) / (p == cut).sum()
    )
    return np.dot(weights, y) / y.sum()


def summarize(results, split):
    rows = []
    for i, (frame, names) in enumerate(
        zip(
            results,
            [
                [
                    "frequency",
                    "logistic",
                    "boost",
                    "logistic_weather",
                    "boost_weather",
                    "hazard",
                    "hazard_weather",
                ],
                [
                    "frequency",
                    "early_logistic",
                    "logistic",
                    "early_logistic_weather",
                    "logistic_weather",
                    "early_hazard",
                    "hazard",
                    "hazard_weather",
                ],
                [
                    "constant",
                    "scaled_size",
                    "ridge",
                    "ridge_weather",
                    "trees",
                    "trees_weather",
                ],
            ],
        )
    ):
        assert not frame.duplicated(KEY).any()
        for day, g in [("pooled", frame), *list(frame.groupby("date"))]:
            for name in names:
                p = g[name].values
                row = {
                    "split": split,
                    "task": ["third_scan", "minute30", "area_hours"][i],
                    "date": day,
                    "model": name,
                    "n": len(g),
                }
                if i < 2:
                    y = g.target.values
                    row.update(
                        events=y.sum(),
                        brier=np.mean((p - y) ** 2),
                        mean_prediction=p.mean(),
                    )
                    if len(set(y)) == 2:
                        row.update(
                            auc=roc_auc_score(y, p), ap=average_precision_score(y, p)
                        )
                else:
                    y = g.area_h.values
                    row.update(
                        mae=np.abs(p - y).mean(),
                        capture=capture(y, p),
                        future_capture=capture(g.remaining.values, p)
                        if g.remaining.sum() > 0
                        else np.nan,
                    )
                rows.append(row)
    return rows


def main():
    obs = pd.read_csv(ROOT / "observations.csv")
    tracks = pd.read_csv(ROOT / "tracks.csv")
    d = snapshots(obs, tracks)
    rows = []
    for name, folds in [
        ("dates", [[day] for day in sorted(d.date.unique())]),
        ("transfer", [TEST]),
    ]:
        outputs = [run_fold(d, fold) for fold in folds]
        results = [pd.concat(parts, ignore_index=True) for parts in zip(*outputs)]
        rows.extend(summarize(results, name))
    scores = pd.DataFrame(rows)
    pooled = scores[scores.date == "pooled"]
    baseline = pd.read_csv(ROOT / "early_scores.csv").query("model=='broad_logistic'")
    np.testing.assert_allclose(
        pooled.query("model=='logistic' and task=='third_scan'").brier,
        baseline.brier.values[::-1],
        rtol=1e-6,
    )
    pooled.to_csv(ROOT / "new_scores.csv", index=False, float_format="%.8g")
    scores[scores.date != "pooled"].to_csv(
        ROOT / "new_daily.csv", index=False, float_format="%.8g"
    )
    daily = scores[(scores.date != "pooled") & (scores.split == "dates")]
    rng = np.random.default_rng(SEED)
    intervals = []
    for task, base, new in [
        ("third_scan", "logistic", "logistic_weather"),
        ("minute30", "early_hazard", "hazard"),
        ("minute30", "early_logistic", "logistic"),
        ("minute30", "logistic", "hazard"),
    ]:
        pair = daily[daily.task == task].pivot(
            index="date", columns="model", values="brier"
        )
        n = (
            daily[(daily.task == task) & (daily.model == new)]
            .set_index("date")
            .loc[pair.index, "n"]
            .to_numpy()
        )
        gap = (pair[new] - pair[base]).to_numpy()
        idx = rng.integers(len(n), size=(10000, len(n)))
        boot = (n * gap)[idx].sum(axis=1) / n[idx].sum(axis=1)
        intervals.append(
            {
                "task": task,
                "base": base,
                "new": new,
                "days": len(n),
                "wins": int((gap < 0).sum()),
                "delta": np.average(gap, weights=n),
                "low": np.quantile(boot, 0.025),
                "high": np.quantile(boot, 0.975),
            }
        )
    pd.DataFrame(intervals).to_csv(
        ROOT / "new_intervals.csv", index=False, float_format="%.7g"
    )
    print(pooled.round(4).to_string(index=False))


if __name__ == "__main__":
    main()
