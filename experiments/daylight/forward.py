"""Freeze the added humidity adjustment after June and evaluate July–December."""

import sys

import numpy as np
import pandas as pd
from annual import features, loss
from intervals import compare
from model import out
from scipy.optimize import minimize
from threadpoolctl import threadpool_limits


def fit(train):
    design = np.column_stack(
        [
            np.ones(len(train)),
            (np.log(np.maximum(train.upwind.values, 1e-6)) + 4) / 2,
            (train.rhi.values - 70) / 30,
        ]
    )
    result = minimize(
        loss,
        [-8.0, 1.0, 0.0],
        args=(design, train.traffic_km.values, train.positive_cell_area_weight.values),
        method="L-BFGS-B",
        jac=True,
    )
    if not result.success:
        raise RuntimeError(result.message)
    assert result.x[1] > 0
    return 2 * result.x[2] / (30 * result.x[1])


def rank(score, humidity, coefficient):
    return np.log(np.maximum(score, 1e-6)) + coefficient * (humidity - 70)


if __name__ == "__main__":
    with threadpool_limits(limits=1):
        metrics = ["traffic_km", "positive_cell_area_weight", "attributed_km"]
        df = pd.read_parquet(
            sys.argv[1], columns=["date", "lat", "lng", "upwind", *metrics]
        )
        df = pd.concat(
            [features(z.copy()) for _, z in df.groupby("date")], ignore_index=True
        )
        train = df.date < "20240701"
        first = fit(df.loc[train])
        frozen = df.loc[~train].copy()
        frozen["humidity"] = rank(frozen.upwind, frozen.rhi, first)
        frozen["week"] = (pd.to_datetime(frozen.date).dt.dayofyear - 1) // 7
        report = compare(frozen, metrics, [("humidity", "upwind")], "July-December")
        report["test_dates"] = frozen.date.nunique()
        report["train_dates"] = df.loc[train, "date"].nunique()
        report.to_csv(out / "forward.csv", index=False, float_format="%.6f")
        print(report.to_string(index=False))
        coefficients = pd.DataFrame(
            {
                "training_period": ["2024 H1", "2024 full for future tests"],
                "log_rank_per_RHi_point": [first, fit(df)],
            }
        )
        print(coefficients)
        coefficients.to_csv(out / "humidity_coefficients.csv", index=False)
