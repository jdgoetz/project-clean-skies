# What the published contrail benchmarks tell us

Research note prepared December 4, 2026. These are **real published aggregate results for 2024**, not a live sky report and not a new replication of raw satellite processing.

## The useful finding

Forecast assessment depends on the observation source and the amount of airspace/traffic flagged. At the example 10% exposure cap, Google's CONUS point catches a larger share of satellite-observed persistent regions, while the other forecast's selected point has higher IAGOS and GRUAN hit rates. The selected exposure shares differ, and uncertainty and sampling differ too. This does not establish an overall winner or a climate-benefit ranking.

## Definitions that prevent misleading conclusions

- Hit rate is observed persistent-contrail-region area inside forecast regions divided by total observed persistent-region area, following the upstream observation preprocessing. It is not precision, all-weather accuracy, or the percentage of warming eliminated.
- The column named `penalty` is flight distance inside forecast regions divided by total sampled flight distance. It is an operational exposure proxy. It is **not** incremental fuel, extra route distance, operating cost, or the share of flights actually rerouted.
- The two forecast controls differ: Google probability thresholds versus Contrails.org horizontal buffers. Compare their tradeoff curves, not the raw control values.
- CONUS denotes the upstream box 134°W–63°W and 20°N–50°N; global observation networks are not spatially uniform. ContrailWatch is absent from the global result, not zero.

![Published tradeoff curves](benchmark_tradeoffs.png)

## Annual points under a 10% exposure cap

Each row is the largest published exposure share at or below the chosen cap. No interpolation, extrapolation, or re-optimization of the science model was performed. Parentheses retain upstream 95% confidence intervals; selection is based on the point estimate, not its upper confidence limit.

| Region | Period | Forecast | Flight-distance exposure | IAGOS hit rate | GRUAN hit rate | ContrailWatch hit rate |
|---|---|---|---:|---:|---:|---:|
| conus | annual | contrails-org | 8.8% (8.2%–9.3%) | 68.6% (63.4%–73.2%) | 65.6% (54.3%–75.9%) | 54.4% (53.0%–55.8%) |
| conus | annual | google | 8.1% (7.6%–8.6%) | 63.9% (59.3%–68.2%) | 40.9% (26.3%–54.9%) | 65.7% (64.3%–67.0%) |
| global | annual | contrails-org | 9.6% (9.3%–9.9%) | 70.1% (68.6%–71.5%) | 70.7% (69.3%–72.1%) | Not available |
| global | annual | google | 9.8% (9.4%–10.1%) | 64.8% (62.9%–66.6%) | 66.2% (64.4%–67.9%) | Not available |

## Seasonal points under the same cap

These describe seasonal forecast performance, not the total amount of seasonal contrail warming. For example, a high summer hit rate does not mean summer causes the most warming. Seasons are inherited from the upstream global benchmark; they should not be interpreted as locally defined hemispheric seasons.

| Region | Period | Forecast | Flight-distance exposure | IAGOS hit rate | GRUAN hit rate | ContrailWatch hit rate |
|---|---|---|---:|---:|---:|---:|
| global | autumn | contrails-org | 9.1% (8.7%–9.5%) | 68.3% (65.1%–71.2%) | 71.5% (68.8%–74.0%) | Not available |
| global | autumn | google | 9.1% (8.8%–9.5%) | 56.1% (52.2%–59.7%) | 64.7% (61.4%–67.9%) | Not available |
| global | spring | contrails-org | 8.4% (8.1%–8.7%) | 54.0% (51.3%–56.7%) | 58.5% (55.6%–61.5%) | Not available |
| global | spring | google | 8.2% (7.8%–8.5%) | 58.1% (54.4%–61.8%) | 54.0% (49.5%–58.4%) | Not available |
| global | summer | contrails-org | 8.7% (8.3%–9.1%) | 81.4% (79.3%–83.3%) | 76.9% (74.2%–79.5%) | Not available |
| global | summer | google | 9.8% (9.3%–10.2%) | 72.6% (69.4%–75.7%) | 72.0% (68.7%–75.1%) | Not available |
| global | winter | contrails-org | 9.0% (8.6%–9.4%) | 64.0% (61.4%–66.4%) | 65.7% (62.1%–68.9%) | Not available |
| global | winter | google | 9.5% (9.1%–10.0%) | 61.9% (58.7%–64.9%) | 63.5% (59.9%–67.0%) | Not available |

## What this supports doing next

The next useful analysis is geographic: retain latitude/longitude when calculating hit-area and flight-distance contributions, aggregate by map cell, display the exposure tradeoff, and mask poorly sampled cells. The published CSV already sums away this geography, so it cannot be used to reconstruct the requested map. Cloud-condition analysis similarly needs an independently defined background-cloud field.

Use day-cluster bootstrap intervals, matching the upstream temporal resampling approach, and add sensitivity to coarser blocks if weather persistence demands it. Adjacent cells and samples from the same weather system are not independent trials. The small synthetic fixture in this project checks arithmetic and aggregation only.

## Reproduction and provenance

Input: 132 rows from ContrailBench v1 at commit `8d66e0b5ba9a95a672e9bb75af0173daac79ad57`. The report reproduces the released aggregate CSV and preserves its intervals. It does not re-run the upstream 10,000-resample bootstrap. The run manifest records the SHA-256 of the input. Groups with no point below the cap: none.

Sources: [upstream CSV](https://github.com/contrailcirrus/contrail-bench/blob/8d66e0b5ba9a95a672e9bb75af0173daac79ad57/reports/v1/benchmarks.csv), [analysis notebook](https://github.com/contrailcirrus/contrail-bench/blob/8d66e0b5ba9a95a672e9bb75af0173daac79ad57/reports/v1/analysis.ipynb), [published report](https://bench.contrails.org/reports/v1/v1.html).
