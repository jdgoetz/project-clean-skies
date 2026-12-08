"""Generate deterministic synthetic software fixtures. These are not real flights."""
from pathlib import Path
import json
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
out = ROOT / "data/synthetic"; out.mkdir(parents=True, exist_ok=True)
rng = np.random.default_rng(42)
rows = []
for day in range(60):
    for j in range(12):
        t = pd.Timestamp("2024-01-01", tz="UTC") + pd.Timedelta(days=day, hours=j)
        rh = rng.uniform(.6, 1.4); temp = rng.uniform(210, 235)
        p = 1 / (1 + np.exp(-(-1.5 + 4*(rh-1) - .08*(temp-220))))
        rows.append(dict(segment_id=f"S{day}-{j}", flight_id=f"F{day}-{j//3}", time=t.isoformat(),
            forecast_probability=float(np.clip(p*.65+.1, .001, .999)), temperature_k=temp,
            relative_humidity_ice=rh, flight_level=350, forecast_lead_hours=12,
            cloud_fraction=rng.uniform(0, 1), label=int(rng.random()<p), data_kind="synthetic"))
pd.DataFrame(rows).to_csv(out / "ml_segments.csv", index=False)
spatial=[]
for day in range(5):
    for i,(lat,lon) in enumerate([(42,-72),(42,-62),(47,-72),(47,-62)]):
        if i == 3 and day > 0: continue
        for threshold in [.02,.05]:
            area=100.; hit=area*(.85-i*.1-(.1 if threshold>.02 else 0))
            spatial.append(dict(record_id=f"D{day}C{i}",time=f"2024-01-0{day+1}T12:00:00Z",
                latitude=lat,longitude=lon,flight_level=350,forecast="synthetic-model",threshold=threshold,
                cloud_condition="unknown",observed_pcr_area=area,observed_pcr_area_in_forecast_pcr=hit,
                adsb_dist=1000.,adsb_dist_in_forecast_pcr=200. if threshold==.02 else 100.))
pd.DataFrame(spatial).to_csv(out / "spatial_contributions.csv",index=False)
base=dict(flight_id="SYNTHETIC-FLIGHT-001",operator_id="DEMO-AIRLINE",baseline_frozen_at="2024-01-01T09:00:00Z",
    recommendation_at="2024-01-01T09:30:00Z",departure_at="2024-01-01T10:00:00Z",baseline_hash="a"*64,
    forecast_hash="b"*64,trajectory_hash="c"*64,methodology_version="synthetic-method-v0",metric="GWP100",
    review_status="approved",reviewer_id="DEMO-REVIEWER",evidence_complete=True,additionality_confirmed=True,
    extra_fuel_included=True,net_benefit_lower_bound_kg_co2e="5000",incremental_cost_usd="80.00")
examples=[base,dict(base,flight_id="SYNTHETIC-FLIGHT-002",evidence_complete=False),
          dict(base,flight_id="SYNTHETIC-FLIGHT-003",net_benefit_lower_bound_kg_co2e="-100")]
(out / "verified_assessments.json").write_text(json.dumps(examples,indent=2),encoding="utf-8")
print("Generated synthetic fixtures")
