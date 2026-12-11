"""Run with python -m unittest test_tracking from this directory."""

import unittest
from types import SimpleNamespace

import numpy as np
import pandas as pd

from associate import choose, support, unique
from geometry import nx, ny
from link_masks import describe, links, objects, representatives
from track_survival import fit, forecasts, losses


class Identity:
    def transport(self, xy, m, p, dt):
        return xy.copy()


def clouds(m, spans=((250, 290),)):
    a = np.zeros((ny, nx), np.uint8)
    for lo, hi in spans:
        a[100:102, lo:hi] = 191
    return objects(a, m, 39)


class TrackingTests(unittest.TestCase):
    def test_disappearance(self):
        frames = {m: clouds(m) for m in (0, 5, 15)}
        p, f, a = links(frames, Identity())
        ((i, seq, branch, n),) = list(representatives(p, f, a))
        row = describe("20240118", i, seq, branch, n)
        self.assertEqual((row["landmark"], row["duration"], row["gaps"]), (15, 15, 1))
        self.assertFalse(row["censored"])
        self.assertFalse(
            list(representatives(*links(frames, Identity(), bridge=False)))
        )
        self.assertFalse(list(representatives(*links(frames, Identity(), offset=35))))
        self.assertFalse(
            list(
                representatives(*links({m: clouds(m) for m in [0, 5, 20]}, Identity()))
            )
        )

    def test_split_merge(self):
        frames = {m: clouds(m, [(250, 268), (271, 290)]) for m in (5, 10, 15, 20)}
        frames[0] = clouds(0)
        frames[25] = clouds(25)
        rows = list(representatives(*links(dict(sorted(frames.items())), Identity())))
        self.assertEqual(len(rows), 1)
        self.assertTrue(rows[0][2])
        self.assertEqual(rows[0][1][0].time, 0)

    def test_empty(self):
        self.assertEqual(list(representatives(*links({0: [], 5: []}, Identity()))), [])
        cols = ["offset", "support", "family", "flight", "passes"]
        self.assertTrue(unique(pd.DataFrame(columns=cols)).empty)

    def test_geometry(self):
        row = SimpleNamespace(pixels=np.arange(376, 394) + 256 * nx, angle=0, heading=0)
        data = pd.DataFrame({"flight": [1, 1, 2, 2]})
        mid = np.array([[-8, 0], [8, 0], [0, 0], [0, 5]])
        vec = np.array([[16, 0], [16, 0], [0, 16], [0, 16]])
        ok = support(row, data, mid, vec, 0)
        self.assertEqual(list(ok), [1])
        self.assertEqual(choose(ok, ok)["flight"], 1)
        self.assertIsNone(choose(ok, support(row, data, mid, vec, 35)))
        self.assertFalse(choose({**ok, 2: ok[1]}, {**ok, 2: ok[1]})["passes"])
        self.assertIsNone(choose(ok, {1: (1, 1, [2, 3])}))

    def test_distinct_aircraft(self):
        x = pd.DataFrame(
            {
                "offset": [0, 0, 0, 35],
                "support": [1, 0.9, 0.8, 0.7],
                "family": [1, 2, 3, 4],
                "flight": [1, 1, 1, 1],
                "passes": [False, True, True, True],
            }
        )
        got = unique(x)
        self.assertEqual(list(got.loc[got.retained, "family"]), [2, 4])

    def test_conditional_survival(self):
        t = np.array([[10, 10], [10, 20], [0, 1]])
        np.testing.assert_allclose(
            np.exp(-losses(t, 1, 0)), [1 - np.exp(-5 / 60), np.exp(-10 / 60)]
        )
        rng = np.random.default_rng(7)
        entry = rng.choice([10, 15, 20], 10000)
        k, rate = 0.8, 1.35
        duration = (
            (rng.exponential(size=len(entry)) + (rate * entry / 60) ** k) ** (1 / k)
            * 60
            / rate
        )
        data = pd.DataFrame(
            {
                "entry": entry,
                "duration": np.floor(np.minimum(duration, 120) / 5) * 5,
                "censored": duration >= 120,
                "date": "simulated",
                "family": range(len(entry)),
            }
        )
        a, b, *_ = fit(data)
        self.assertAlmostEqual(a, k, delta=0.05)
        self.assertAlmostEqual(np.exp(b), rate, delta=0.075)
        y = forecasts(data, data.iloc[:20], "refit", [])
        self.assertTrue((y.p30 > y.p60).all() and (y.p60 > y.p90).all())


if __name__ == "__main__":
    unittest.main()
