# Proposed data contracts

All times must carry a UTC offset and be normalized to UTC. Keep original units and explicit canonical units. Provider probability percentages and fraction probabilities are different types.

| Table | Grain / key | Core fields |
|---|---|---|
| raw_manifest | provider + object hash | source URI, fetch time, license, event bounds, bytes, model/data version |
| forecast_grid_manifest | issue + valid time + product + version | altitude units, geographic extent, variable units, object hash, receipt time |
| flight_plan | operator + flight ID + plan version | departure, baseline/alternative role, issue/acceptance times, aircraft, route object hash |
| flight_segment | flight + trajectory version + segment | time bounds, coordinates, altitude, length, source confidence |
| observation | source + observation ID + version | location/time, observed target, coverage/quality, cloud state, available-at timestamp |
| prediction | model + flight segment + decision time | persistence probability, forecast issue, features hash, uncertainty, abstention |
| decision | flight + intervention version | frozen baseline, alternatives, accepted option, dispatcher/ATC status, reasons |
| benefit_assessment | flight/segment + methodology + revision | metric/horizon, paired baseline/flown effects, extra emissions, benefit distribution, evidence coverage, reviewer |
| credit_event | unique event ID | program, benefit key, operator, currency, amount, status, reversal link, evidence hash |

## Spatial prototype input

`record_id,time,latitude,longitude,flight_level,forecast,threshold,cloud_condition,observed_pcr_area,observed_pcr_area_in_forecast_pcr,adsb_dist,adsb_dist_in_forecast_pcr`

Area units must be consistent (recommended m²); distance units must be consistent (recommended m). A zero denominator denotes no valid observations in that population, not evidence of no contrail. Missing source coverage should be tracked separately upstream. `record_id` identifies the contributing sample, not an arbitrary CSV row number; duplicate forecast/sample keys are rejected. Do not combine observation sources in one call without extending the grouping keys. The fixture contains a single synthetic observation source.

## ML prototype input

One row per unique segment with `segment_id,flight_id,time,forecast_probability,temperature_k,relative_humidity_ice,flight_level,forecast_lead_hours,cloud_fraction,label`. Labels are 0/1 only when independently established under adequate observation coverage. The initial harness enforces non-overlapping flight IDs across temporal splits but cannot establish scientifically correct labeling, observation independence, or feature availability from a CSV alone. Add issue/receipt/decision/label-availability timestamps before real-data use, as specified in the ML plan.

## Open integration questions

Can archived forecast vintages be obtained for the exact decision times? Which observation products permit the intended research and later operational use? How can true negatives be established? Can geographic sufficient statistics be exported without exposing restricted flight records? Which party can attest the ordinary plan, incremental fuel, and additionality? What independent reviewer and cross-program registry will prevent duplicate benefits?
