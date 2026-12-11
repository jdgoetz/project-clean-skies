"""Cross-fit interval-censored Weibull regression using only pre-passage predictors."""

import numpy as np
from scipy.optimize import minimize
from sklearn.preprocessing import StandardScaler


def duration_weight(train, test):
    # Predict time under the detectable survival curve, assuming a constant footprint
    # conditional on survival. Daylight at every sampled time in this region.
    subset = train[train.a20 > 0]
    predictors = ["dt37", "feet", "rh_mean", "shear"]
    scaler = StandardScaler().fit(subset[predictors])
    x = scaler.transform(subset[predictors])
    times = np.array([0, 20, 40, 70, 100]) / 60
    presence = subset[["a20", "a40", "a60", "a90", "a120"]].values > 0
    last = np.cumprod(presence, axis=1).sum(axis=1) - 1
    failed = last < 4

    def nll(v):
        shape = np.exp(v[0])
        rate = np.exp(v[1] + x @ v[2:])
        cumulative = (rate[:, None] * times) ** shape
        left = cumulative[np.arange(len(last)), last]
        right = cumulative[failed, last[failed] + 1]
        event = -np.expm1(-(right - left[failed]))
        loglik = -left.sum() + np.log(np.maximum(event, 1e-30)).sum()
        return -loglik / len(x) + 0.1 * np.sum(v[2:] ** 2)

    fit = minimize(
        nll,
        np.zeros(2 + x.shape[1]),
        method="L-BFGS-B",
        bounds=[(-2, 2), (-4, 4)] + [(-1.5, 1.5)] * x.shape[1],
    )
    if not fit.success:
        raise RuntimeError(fit.message)
    v = fit.x
    rate = np.exp(v[1] + scaler.transform(test[predictors]) @ v[2:])
    survival = np.exp(-((rate[:, None] * times) ** np.exp(v[0])))
    return np.trapezoid(survival, x=times, axis=1), v
