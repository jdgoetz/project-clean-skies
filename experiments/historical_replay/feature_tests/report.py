"""Write the comparison, including model selection, coverage and full-precision scores."""
from pathlib import Path
import json
import pandas as pd, numpy as np
from features import GROUPS
ROOT=Path('feature_tests')
names={'baseline':'Three-altitude baseline','downwind':'Downwind humidity','vertical_motion':'Vertical air motion','cloud_ice':'Cloud ice','snow':'Snow','cloud_cover':'Cloud cover','rotation':'Wind rotation','spreading':'Wind divergence','all':'All seven groups','selected_subset':'Selected subset'}
scores=pd.read_csv(ROOT/'scores.csv').set_index('variant')
plan=json.loads((ROOT/'selection.json').read_text())
cov=pd.read_csv(ROOT/'train_coverage.csv'); available=pd.read_csv(ROOT/'test_availability.csv')
assert len(available)==363 and cov.window.nunique()==28 and cov.rows.sum()==1738307
assert np.isclose(scores.traffic_share,.1).all()
winner=plan['cv_choice']; high=scores.area_capture.idxmax()
def group_list(key):return ', '.join(names[g].lower() for g in plan['variants'][key]) or 'original inputs only'
def score(key):return 100*scores.at[key,'area_capture']
lines=['# Forecast feature comparison','',
       f'On the 363 benchmark dates in 2024, **{names[high].lower()}** had the highest observed area capture, **{score(high):.2f}%**. The unchanged baseline captured {score("baseline"):.2f}%. Every variant flagged 10% of total flight distance.',
       '',f'The historical cross-validation choice was **{names[winner].lower()}**, with {score(winner):.2f}% area capture in 2024. Its added inputs were {group_list(winner)}.',
       '', '| Added features | Historical fold segment capture | 2024 area capture | Change from baseline, points | 2024 matched km capture |','| --- | ---: | ---: | ---: | ---: |']
for key,r in scores.iterrows():
    lines.append(f'| {names[key]} | {100*r.cv_segment_capture:.2f}% | {100*r.area_capture:.2f}% | {r.delta_points:+.2f} | {100*r.km_capture:.2f}% |')
if 'selected_subset' in scores.index:lines.extend(['',f'The selected subset combined {group_list("selected_subset")}.'])
lines.extend(['','## What went into each test','',
'The baseline uses temperature, horizontal wind, latitude, longitude, altitude, local time, time of year and humidity at three pressure levels. The feature table below gives the count of training windows and rows where each added group was usable. Each fit retained all labeled rows. The histogram-based tree accepts missing values for fields absent from an older weather archive. All seven groups are available on all 363 evaluation dates.','',
'| Group | New model inputs | Training windows with data | Training rows with data |','| --- | --- | ---: | ---: |'])
defs={'downwind':'Mean and final relative humidity along a two-hour horizontal plume path, sampled every ten minutes at release pressure.',
'vertical_motion':'Local pressure velocity in Pa/s. Negative values indicate rising air.',
'cloud_ice':'Cloud ice mixing ratio at the release pressure, in kg/kg.',
'snow':'Snow mixing ratio at the release pressure, in kg/kg.',
'cloud_cover':'Cloud fraction at the release pressure, expressed as a percentage.',
'rotation':'Relative vertical vorticity calculated from horizontal winds, in inverse seconds.',
'spreading':'Horizontal divergence calculated from the same winds, in inverse seconds.'}
for k,cols in GROUPS.items():
    counts=cov[cols].min(axis=1)
    lines.append(f'| {names[k]} | {defs[k]} | {cov.loc[counts>0,"window"].nunique()} | {counts.sum():,} |')
lines.extend(['','## Validation and interpretation','',
'The tree settings, folds, baseline humidity features, target cells and traffic budget are fixed. Single additions each use the complete baseline. The all-features model uses all seven groups. A sparse combination takes up to three groups with positive single-group gains on the historical folds. Each group is ranked by segment capture at a 10% segment budget within each held-out fold, weighted by its positive segment count. The highest historical score selects the model before the 2024 scores are opened. Each final tree fits all 28 training windows, with calibration based on predictions for held-out whole windows.','',
'For 2024, the decision cutoff is 17:50 UTC for the 18 UTC regional hour at FL340. Both the 18 UTC and the 21 UTC weather grids came from the same archived forecast cycle and were available by the cutoff on every test date. Downwind sampling interpolates those forecast fields over time. Training uses the same cycles and nearest three-hour valid-time alignment as the baseline. The two-hour path stays at its release pressure. Real minute-by-minute aircraft passage times are unavailable in this hourly benchmark.','',
'The score is the share of area-weighted satellite-positive grid cells captured at a fixed share of total flown distance. Matched-kilometer capture is reported separately. Historical fold scores use segment labels and segment counts, so their percentages have a different denominator. The 2024 benchmark was used to compare earlier features. Its maximum is an exploratory result pending evaluation on fresh dates.','',
'[Full-precision scores](scores.csv) · [Window and feature coverage](train_coverage.csv) · [Forecast availability](test_availability.csv) · [Historical selection](selection.json)'])
seasonal_note=ROOT.parent/'diagnostics/google_seasons.md'
if seasonal_note.is_file():lines.extend(['','[Google comparison at matched seasonal flight-distance budgets](../diagnostics/google_seasons.md)'])
(ROOT/'RESULTS.md').write_text('\n'.join(lines)+'\n')
