"""Check the direction and units of forecast pressure velocity against an analytic profile."""

import unittest

import numpy as np

from plume3d.trajectory import follow


class UniformWind:
    def __init__(self, omega):
        self.omega = omega

    def coords(self, lat, lon, pressure):
        return lat, lon, pressure

    def sample(self, field, coords):
        pressure = coords[2]
        if field == "rh":
            return pressure / 5
        if field == "ice":
            return pressure * 1e-8
        return np.full_like(pressure, self.omega if field == "omega" else 0.0)


class VerticalPathTest(unittest.TestCase):
    def test_final_pressure_and_features(self):
        release = np.array([250.0])
        for omega in [-0.1, 0.0, 0.1]:
            with self.subTest(omega=omega):
                weather = UniformWind(omega)
                for vertical in [False, True]:
                    fields, displacement = follow(
                        weather, weather, [40], [-80], release, vertical
                    )
                    step = omega * 600 / 100 if vertical else 0.0
                    pressure = release + step * np.arange(1, 13)
                    np.testing.assert_allclose(fields["end_rh"], pressure[-1] / 5)
                    np.testing.assert_allclose(
                        fields["mean_ice"], pressure.mean() * 1e-8
                    )
                    np.testing.assert_allclose(displacement, abs(12 * step))


if __name__ == "__main__":
    unittest.main()
