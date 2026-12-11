"""Reconcile the exported observation and family tables without any raw archives."""

import numpy as np
import pandas as pd

from track_survival import out


def audit():
    f = pd.read_csv(out / "tracks.csv")
    obs = pd.read_csv(out / "observations.csv")
    counts = pd.read_csv(out / "matches.csv")
    counts = counts[counts.offset == 0].set_index("date").sort_index()
    linkage = pd.read_csv(out / "linkage.csv")
    links = linkage[linkage.variant == "primary"].set_index("date").sort_index()
    assert not f.duplicated(["date", "family"]).any()
    assert not obs.duplicated(["date", "family", "minute"]).any()
    assert (f.screened <= f.paired).all()
    assert f.loc[f.screened, "before"].le(0.15).all()
    assert f.loc[f.screened, "third_cover"].ge(0.5).all()
    assert f.loc[f.screened, "coverage"].ge(0.70).all()
    assert f.loc[f.screened, "runner_up"].le(0.50).all()
    assert f.loc[f.screened, "support"].ge(0.70).all()
    assert (
        links.families == f.groupby("date").size().reindex(links.index, fill_value=0)
    ).all()
    assert (
        counts.retained
        == f.groupby("date").paired.sum().reindex(counts.index, fill_value=0)
    ).all()
    assert (
        counts.screened
        == f.groupby("date").screened.sum().reindex(counts.index, fill_value=0)
    ).all()
    g = obs.groupby(["date", "family"])
    assert len(g) == len(f)
    for a in f.itertuples():
        part = g.get_group((a.date, a.family)).sort_values("minute")
        m = part.minute.to_numpy()
        assert (len(m), m[0], m[2], m[-1]) == (
            a.observations,
            a.start,
            a.landmark,
            a.end,
        )
        assert set(np.diff(m)) <= {5, 10}
        assert (np.diff(m) == 10).sum() == a.gaps
        assert np.isclose(np.trapezoid(part.area, x=m / 60), a.area_h, rtol=1e-6)
    assert len(obs) == f.observations.sum()
    print(
        "Validated",
        len(counts),
        "dates,",
        len(obs),
        "observations,",
        len(f),
        "families,",
        sum(f.paired),
        "links and",
        sum(f.screened),
        "screened candidates.",
    )


if __name__ == "__main__":
    audit()
