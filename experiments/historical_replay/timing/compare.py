"""Replay the two decision cutoffs with the frozen three-altitude model."""
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from scipy.interpolate import RegularGridInterpolator
from threadpoolctl import threadpool_limits

import argparse

parser = argparse.ArgumentParser(description="Compare 60- and 10-minute leads on the 363 paired 2024 dates.")
parser.add_argument("--data", type=Path, default=Path("timing/data"))
parser.add_argument("--output", type=Path, default=Path("ten_minute_results.csv"))
args = parser.parse_args()
data = args.data
manifest = pd.read_csv(data / 'timing_manifest.csv', parse_dates=['date', 'hour_archived', 'ten_archived'])
targets = pd.to_datetime(manifest.date, utc=True) + pd.Timedelta(hours=18)
assert len(manifest) == manifest.date.nunique() == 363
assert (manifest.hour_archived <= targets - pd.Timedelta(hours=1)).all()
assert (manifest.ten_archived <= targets - pd.Timedelta(minutes=10)).all()
changed = manifest.hour_grid.ne(manifest.ten_grid)
assert (manifest.hour_cycle.eq(12) | changed).all()
print(f'{changed.sum()} of {len(manifest)} dates admitted a newer weather cycle.')
print(manifest.loc[changed, ['date', 'hour_cycle', 'ten_cycle', 'ten_archived']].to_string(index=False))

columns, tree, calibration = joblib.load(data / 'three_altitude_model.joblib')
with np.load(data / 'forecast_inputs.npz') as weather:
    cubes = weather['values']
    fields = weather['fields'].tolist()
    axes = (weather['lat'], weather['lon'])
    altitude = weather['altitude'].item()

def predict(grid_id, coordinates, target):
    met = {key: RegularGridInterpolator(axes, values)(coordinates)
           for key, values in zip(fields, cubes[grid_id])}
    frame = pd.DataFrame(met)
    frame['lat'], frame['lng'] = coordinates.T
    frame['altitude'] = altitude
    solar_hour = target.hour + target.minute / 60 + frame.lng / 15
    annual_phase = target.day_of_year / 365.25
    frame['solar_sin'] = np.sin(2 * np.pi * solar_hour / 24)
    frame['solar_cos'] = np.cos(2 * np.pi * solar_hour / 24)
    frame['season_sin'] = np.sin(2 * np.pi * annual_phase)
    frame['season_cos'] = np.cos(2 * np.pi * annual_phase)
    raw = np.clip(tree.predict_proba(frame[columns])[:, 1], 1e-7, 1 - 1e-7)
    logits = np.log(raw / (1 - raw)).reshape(-1, 1)
    return calibration.predict_proba(logits)[:, 1]

cells = pq.ParquetFile(data / 'benchmark_cells.parquet')
assert cells.num_row_groups == len(manifest)
parts = []
with threadpool_limits(limits=2):
    for i, row in manifest.iterrows():
        block = cells.read_row_group(i).to_pandas()
        assert block.date_index.eq(i).all()
        xy = block[['latitude', 'longitude']].to_numpy()
        early = predict(row.hour_grid, xy, targets[i])
        late = early if row.ten_grid == row.hour_grid else predict(row.ten_grid, xy, targets[i])
        parts.append(pd.DataFrame({
            'date_index': i, 'score_60': early, 'score_10': late,
            'traffic_km': block.flight_distance / 1000,
            'matched_km': block.attributed_flight_distance / 1000,
            'positive_area': np.where(block.attributed_flight_distance > 0, np.cos(np.deg2rad(xy[:, 0])), 0)
        }))
rows = pd.concat(parts, ignore_index=True)
del parts
assert np.isfinite(rows).all().all()
assert set(rows.loc[rows.score_60.ne(rows.score_10), 'date_index']) == set(manifest.index[changed])
print(f'{len(rows):,} grid-cell and date combinations scored.')

def at_budget(frame, score_column, budget=0.10):
    traffic = frame.groupby(score_column).traffic_km.sum().sort_index(ascending=False)
    accumulated = traffic.cumsum()
    target_distance = accumulated.iloc[-1] * budget
    boundary = accumulated.searchsorted(target_distance)
    cutoff = traffic.index[boundary]
    tie = np.clip(1 - (accumulated.iloc[boundary] - target_distance) / traffic.iloc[boundary], 0, 1)
    score = frame[score_column]
    selection = np.where(score > cutoff, 1., np.where(score == cutoff, tie, 0.))
    return {label: np.dot(selection, frame[key]) / frame[key].sum()
            for label, key in [('flight_share','traffic_km'),('area_capture','positive_area'),('km_capture','matched_km')]}

result = pd.DataFrame([at_budget(rows, 'score_60'), at_budget(rows, 'score_10')], index=[60, 10])
result.index.name = 'lead_minutes'
old_run = pd.read_csv(data / 'humidity_reference.csv').query("model == 'coarse_profile' and group == 'annual'").iloc[0]
assert np.allclose(result.flight_share, .10)
assert np.isclose(result.loc[60, 'area_capture'], old_run.area_capture, atol=1e-9, rtol=0)
assert np.isclose(result.loc[60, 'km_capture'], old_run.km_capture, atol=1e-9, rtol=0)
print((100 * result).round(4).to_string())
difference = 100 * (result.loc[10, 'area_capture'] - result.loc[60, 'area_capture'])
print(f'Area capture changed by {difference:+.4f} percentage points.')
result.to_csv(args.output)
