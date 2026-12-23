# Project Clean Skies

## The Climate and Economic Case for Contrail Avoidance in the United States

**Preliminary Research Report | December 2026**

---

## Executive Summary

The evidence supports pursuing contrail avoidance as a potentially cost-effective climate intervention. A relatively small proportion of flights produces a disproportionate share of contrail warming, creating an opportunity to target operational changes where they have the greatest benefit.

The central conclusion for Project Clean Skies is that **the economic case could remain favorable even with substantial forecasting errors**. The more important research question is whether we can consistently identify the flights responsible for the greatest warming and select alternative routes that actually reduce it.

| Key metric | Estimate | Evidence |
|---|---:|---|
| Average contrail radiative forcing over the USA | 414 mW/m² | Published 2019 modeling study |
| Illustrative annual U.S. contrail climate cost | **$3.77 billion** | Calculated scenario |
| Annual nationwide avoidance program cost | **$36 million** | Planning scenario |
| Additional annual fuel-related climate cost | $6.32 million | Calculated scenario |
| Break-even reduction in contrail warming | **1.12%** | Calculated scenario |
| Annual net benefit at 15% warming reduction | **$523 million** | Calculated scenario |
| Annual net benefit at 30% warming reduction | **$1.09 billion** | Calculated scenario |
| Clean Skies main-branch area capture | 61.53% | Project benchmark |
| Clean Skies experimental area capture | **63.21%** | Separate research branch |
| Google area capture | 65.73% | Published benchmark comparison |

The financial figures represent a preliminary economic model. They depend on explicitly stated assumptions about climate valuation, rerouting costs and effectiveness.

This report draws on previously retrieved research, published references and repository results. The economic calculations were checked independently. A fresh literature review and independent empirical validation remain outstanding.

---

# A. How Much Climate Change Do Contrails Cause?

## 1. The Physical Mechanism

Aircraft engines release water vapor and particles into extremely cold air at cruising altitude. Under suitable atmospheric conditions, ice crystals form and create condensation trails.

These trails can disappear within seconds or persist for hours, spreading into extensive cirrus clouds.

Contrails affect Earth's energy balance through two competing mechanisms.

| Mechanism | Climate effect |
|---|---|
| Reflection of incoming solar radiation | Cooling |
| Interception of outgoing infrared radiation | Warming |
| Combined effect across global aviation | Net warming |

Nighttime contrails generally have a greater tendency toward warming because there is no incoming sunlight to reflect.

### Why persistence matters

A contrail that lasts three hours can exert a substantially greater cumulative climate effect than one that lasts ten minutes. Its impact also depends on how widely it spreads and how effectively its ice crystals interact with radiation.

This is where the two existing Clean Skies models could work together.

| Model | Contribution to climate estimation |
|---|---|
| Contrail formation forecast | Probability and location of contrail formation |
| Contrail persistence model | Expected lifetime, survival probability and evolving footprint |
| Radiative forcing model | Amount of warming or cooling produced by the evolving contrail |
| Route optimization model | Difference in climate impact between available flight paths |

The first two components already exist in some form within Project Clean Skies. Established research provides much of the mathematics needed for the third.

## 2. What the Major Studies Have Established

| Study | Principal finding | Relevance to Clean Skies |
|---|---|---|
| Schumann, 2012 | Developed CoCiP, a physical model of contrail formation and evolution | Foundation for estimating individual contrail impacts |
| Schumann et al., 2012 | Developed a mathematical model of contrail radiative forcing | Converts physical cloud properties into warming estimates |
| Lee et al., 2021 | Estimated global aviation climate forcing through 2018 | Establishes aviation's overall climate contribution |
| Schumann et al., 2021 | Compared modeled radiation and cloud changes with satellite observations during COVID-19 | Provides a validation methodology |
| Teoh et al., 2024 | Modeled global contrail climate effects using actual flight trajectories from 2019–2021 | Provides geographic and annual impact estimates |
| Platt et al., 2024 | Investigated uncertainty in predicting contrail energy forcing | Provides a framework for improving model confidence |

### Primary sources

- [Schumann, 2012 — CoCiP](https://doi.org/10.5194/gmd-5-543-2012)
- [Schumann et al., 2012 — Radiative forcing model](https://doi.org/10.1175/JAMC-D-11-0242.1)
- [Lee et al., 2021 — Global aviation climate forcing](https://doi.org/10.1016/j.atmosenv.2020.117834)
- [Schumann et al., 2021 — Satellite validation](https://doi.org/10.1029/2021GL092771)
- [Teoh et al., 2024 — Global contrail effects](https://doi.org/10.5194/acp-24-6071-2024)
- [Platt et al., 2024 — Energy forcing uncertainty](https://doi.org/10.1088/2515-7620/ad6ee5)

## 3. Annual Warming Estimates

Teoh et al. provide a particularly useful geographic comparison for our purposes.

### Modeled annual average contrail radiative forcing, 2019

| Region | Radiative forcing |
|---|---:|
| Europe | 876 mW/m² |
| **United States** | **414 mW/m²** |
| East Asia | 64 mW/m² |
| China | 62 mW/m² |
| Global average | 62.1 mW/m² |

The modeled U.S. average was approximately **6.7 times the global average**.

The concentration of air traffic, prevailing atmospheric conditions and typical flight altitudes all contribute to these geographic differences.

The same study estimated a global sensitivity range of 34.8–74.8 mW/m². An earlier assessment estimated global contrail radiative forcing of approximately 111 mW/m² for 2018. Substantial uncertainty remains in the magnitude of the effect.

[Teoh et al., Global aviation contrail climate effects from 2019 to 2021](https://acp.copernicus.org/articles/24/6071/2024/)

## 4. The Mathematics of Contrail Warming

The instantaneous net radiative forcing of a contrail can be represented as

$$
RF_{\text{net}} =
RF_{\text{longwave}} + RF_{\text{shortwave}}
$$

The longwave contribution generally produces warming, while the shortwave contribution generally produces cooling.

To estimate a contrail's cumulative effect, we integrate that forcing across its area and lifetime.

$$
EF_{\text{contrail}} =
\int_0^T \int_{A(t)}
RF_{\text{net}}(x,y,t)\,dA\,dt
$$

Where:

- $EF$ is energy forcing in joules.
- $RF$ is radiative forcing in watts per square meter.
- $A(t)$ is the changing contrail footprint.
- $T$ is the contrail lifetime.

### Illustrative example

Suppose three contrails have the following average characteristics.

| Contrail | Area | Duration | Net forcing | Energy forcing |
|---|---:|---:|---:|---:|
| Short-lived | 100 km² | 10 min | 5 W/m² | 0.30 TJ |
| Persistent | 100 km² | 3 hours | 5 W/m² | 5.40 TJ |
| Persistent and spreading | 500 km² | 3 hours | 10 W/m² | 54.00 TJ |

The third contrail produces **180 times the cumulative energy forcing** of the first.

A detection-based accuracy metric could assign equal importance to all three. An energy-weighted metric would prioritize the third.

That distinction should guide the next generation of Clean Skies.

## 5. Estimating the Annual U.S. Climate Impact

Using the published U.S. average forcing estimate and the approximate area of the contiguous United States gives a first-order geographic calculation.

$$
EF_{\text{USA}} =
0.414 \times 8.08 \times 10^{12}
\times 31{,}536{,}000
$$

$$
\boxed{EF_{\text{USA}}\approx1.055\times10^{20}
\text{ joules/year}}
$$

That is approximately **105.5 exajoules of annual energy forcing**.

This calculation applies the study's regional average to an approximate contiguous-U.S. footprint. A formal national inventory would integrate the original geographic data and account for international flights and contrails drifting across national boundaries.

### Converting this into an economic estimate

One approach is to compare the integrated forcing with the cumulative forcing of CO₂ over an agreed time horizon.

Using an illustrative 100-year conversion of approximately 1.4 trillion joules per metric tonne of CO₂, and an assumed climate-response adjustment of 0.5 for contrails, produces

$$
CO_{2}e \approx
\frac{1.055\times10^{20}\times0.5}
{1.4\times10^{12}}
$$

$$
\boxed{37.7\text{ million tonnes CO₂e annually}}
$$

The adjustment reflects the difference between instantaneous radiative forcing and the resulting climate response. It is a simplifying assumption for this financial analysis. A formal assessment should evaluate multiple climate metrics and time horizons.

### Annual economic exposure

| Assumed climate value per tonne | Estimated annual U.S. climate cost |
|---|---:|
| $50 | $1.88 billion |
| **$100** | **$3.77 billion** |
| $150 | $5.65 billion |
| $190 | $7.16 billion |

The $190 figure is informed by the EPA's 2023 social-cost-of-greenhouse-gases research, which estimated approximately $190 per metric tonne for 2020 CO₂ emissions under its 2% discount-rate case.

Applying a CO₂ social cost to contrail CO₂-equivalent estimates is an economic approximation. Contrails have a much shorter atmospheric lifetime, and the choice of climate metric materially affects the result.

Sources:

- [EPA social cost of greenhouse gases](https://www.epa.gov/environmental-economics/scghg)
- [IPCC radiative forcing and emissions metrics](https://www.ipcc.ch/report/ar5/wg1/)

---

# A.2. Downstream Environmental, Health and Economic Effects

Contrails can simultaneously increase planetary heat retention and reduce incoming sunlight at the surface during daylight.

The local consequences depend on cloud characteristics, season, geography and time of day.

## 6. Agriculture and Photosynthesis

Plants primarily use photosynthetically active radiation, or PAR, covering wavelengths of approximately 400–700 nanometers.

Contrails can influence both direct and diffuse sunlight.

| Potential effect | Expected consequence |
|---|---|
| Reduced total sunlight | Potential reduction in photosynthesis |
| Increased diffuse sunlight | Potential improvement in light penetration through plant canopies |
| Reduced daytime surface temperatures | Possible relief from heat stress |
| Reduced nighttime cooling | Changes in plant respiration and temperature-sensitive development |
| Changes in evaporation | Potential changes in irrigation requirements |

Diffuse light is particularly important. Research has demonstrated that some forests and dense plant canopies can increase carbon uptake under moderately diffuse lighting because more leaves receive usable light.

Consequently, a reduction in direct sunlight alone does not establish a reduction in crop productivity.

Relevant studies include Gu et al. on enhanced forest photosynthesis following the Mount Pinatubo eruption and Mercado et al. on the influence of diffuse radiation on the global land carbon sink.

- [Gu et al., 2003](https://doi.org/10.1126/science.1078366)
- [Mercado et al., 2009](https://doi.org/10.1038/nature07949)

### Illustrative agricultural economic model

Suppose the annual crop production exposed to significant aviation corridors is valued at $100 billion.

| Hypothetical net change in productivity | Annual economic impact |
|---|---:|
| −0.50% | −$500 million |
| −0.10% | −$100 million |
| −0.05% | −$50 million |
| −0.01% | −$10 million |
| +0.05% | +$50 million |

These are sensitivity calculations. Establishing the direction and magnitude of actual agricultural effects would require geographically matched radiation, cloud, weather and crop-yield observations.

This could be investigated using USDA agricultural production data, NASA surface radiation measurements and the Clean Skies contrail footprint estimates.

## 7. Human Health and Vitamin D

Vitamin D production in human skin depends on exposure to ultraviolet B radiation, principally around 290–315 nanometers.

Persistent contrails and resulting cirrus clouds could influence UVB transmission, although several other variables strongly affect exposure.

- Natural cloud coverage and optical thickness.
- Atmospheric ozone.
- Latitude and season.
- Time spent outdoors.
- Clothing and skin pigmentation.
- Diet and supplementation.

A defensible economic assessment would require measuring the incremental change in UVB exposure attributable to contrails and subsequently estimating changes in vitamin D status and health outcomes.

The available research provides insufficient evidence to assign a credible national healthcare cost specifically to contrail-induced vitamin D deficiencies.

[NIH Office of Dietary Supplements — Vitamin D](https://ods.od.nih.gov/factsheets/VitaminD-HealthProfessional/)

## 8. Other Downstream Effects Worth Investigating

| Research area | Potential economic consequence | Current confidence |
|---|---|---|
| Global climate warming | Climate damages and associated economic losses | High confidence in direction |
| Solar photovoltaic generation | Changes in power production | Plausible and measurable |
| Agriculture | Changes in crop yield and irrigation demand | Direction uncertain |
| Daytime and nighttime temperatures | Heating and cooling demand | Regionally variable |
| Vitamin D production | Potential health-related costs | Highly uncertain |
| Ecosystem carbon uptake | Changes in terrestrial carbon absorption | Highly uncertain |

Solar generation and agriculture should be prioritized for additional research because both have measurable economic outputs and existing geographic datasets.

The central economic estimate below excludes these additional effects to avoid speculative valuations and potential double counting.

---

# B. How Much Warming Could Flight Rerouting Prevent?

## 9. Evidence From Existing Research

### Teoh et al., 2020

A study examining air traffic over Japan modeled relatively small altitude changes and estimated that diverting approximately **1.7% of flights could reduce contrail energy forcing by approximately 59%**, with a fleet-wide fuel increase of approximately 0.014%.

The result demonstrates the potential value of highly targeted interventions. Its geographic scope and retrospective modeling limit direct extrapolation to U.S. operations.

[Mitigating the Climate Forcing of Aircraft Contrails by Small-Scale Diversions and Technology Adoption](https://doi.org/10.1021/acs.est.9b05608)

### Google and American Airlines

The initial operational flight trial reported approximately:

- 54% fewer contrails in the experimental comparison.
- 2% additional fuel consumption among participating avoidance flights.
- An estimated mitigation cost of $5–25 per tonne of CO₂-equivalent.

Subsequent research has examined integration into commercial flight-planning systems. Operational compliance, weather uncertainty and air traffic restrictions influence the achievable fleet-wide benefit.

- [Google and American Airlines research](https://blog.google/technology/ai/ai-airlines-contrails-climate-change/)
- [Commercial flight trial research, 2026](https://jecats.copernicus.org/articles/1/6/2026/)

### Teoh et al., 2024

The global research also found that a small percentage of flights accounted for approximately 80% of modeled contrail energy forcing.

This concentration is the underlying reason targeted contrail avoidance could have favorable economics.

## 10. Estimated Cost of a U.S. National Avoidance Program

The following scenario evaluates the financial feasibility of implementing a national program.

### Operating assumptions

| Variable | Assumption |
|---|---:|
| Annual flight legs considered | 10 million |
| Percentage receiving reroutes | 2% |
| Annual reroutes | 200,000 |
| Average original fuel consumption | 5,000 kg |
| Incremental fuel consumption | 2% |
| Additional fuel per reroute | 100 kg |
| Jet fuel price | $0.80/kg |
| Additional operational expense per reroute | $40 |

These assumptions are intended for planning and sensitivity analysis. Actual airline route lengths, aircraft types and altitude changes would produce substantial variation.

### Direct rerouting costs

| Expense | Per reroute | Annual cost |
|---|---:|---:|
| Additional fuel | $80 | $16 million |
| Flight planning, dispatch and operational adjustments | $40 | $8 million |
| **Variable operating cost** | **$120** | **$24 million** |

### Program development and monitoring

| Program component | Estimated annual cost |
|---|---:|
| Initial $15 million development investment amortized over five years | $3 million |
| Engineering, meteorology and operations staff | $4 million |
| Weather data, computing and storage | $2 million |
| Satellite monitoring and independent verification | $2 million |
| Administration and operational coordination | $1 million |
| **Annual program cost** | **$12 million** |

### Total annual expenditure

| Category | Annual cost |
|---|---:|
| Rerouting operations | $24 million |
| Planning and monitoring program | $12 million |
| **Total financial expenditure** | **$36 million** |

The program budget is a bottom-up planning estimate. Actual implementation would require airline, FAA, data-provider and verification-provider cost information.

### Additional CO₂ emissions

Burning one kilogram of conventional jet fuel produces approximately 3.16 kilograms of CO₂.

$$
200{,}000 \times 100 \times 3.16
=63{,}200{,}000\text{ kg CO₂}
$$

This results in approximately **63,200 additional metric tonnes of CO₂ annually**.

At $100 per tonne, that represents another $6.32 million in climate costs.

The combined annual economic cost becomes **$42.32 million**.

---

## 11. Comparing Rerouting With the Cost of Doing Nothing

Using the central climate valuation of $3.77 billion annually:

| Reduction in net contrail warming | Gross annual climate benefit | Annual net economic benefit |
|---|---:|---:|
| 0% | $0 | −$42 million |
| 1% | $37.7 million | −$4.6 million |
| 5% | $188 million | **$146 million** |
| 10% | $377 million | **$335 million** |
| 15% | $565 million | **$523 million** |
| 20% | $754 million | **$711 million** |
| 30% | $1.13 billion | **$1.09 billion** |

### Annual net economic benefit

```text
 5% reduction    █████                         $146M
10% reduction    ███████████                   $335M
15% reduction    █████████████████             $523M
20% reduction    ███████████████████████       $711M
30% reduction    █████████████████████████████ $1.09B
```

### Break-even point

$$
\text{Break-even reduction}
=\frac{\$42.32M}{\$3{,}768.8M}
$$

$$
\boxed{1.12\%}
$$

Under these assumptions, preventing approximately 1.12% of annual contrail warming would cover the program's economic costs.

Even with a substantially lower climate valuation, the modeled break-even threshold remains relatively modest.

| Economic scenario | Annual climate exposure | Break-even reduction |
|---|---:|---:|
| Conservative | $942 million | 4.16% |
| Central | $3.77 billion | 1.12% |
| High | $14.32 billion | 0.34% |

These scenarios vary the assumed climate-response adjustment and monetary value of emissions. They illustrate sensitivity to those assumptions.

---

# B.2. False-Positive Rerouting Costs

## 12. What the Current Clean Skies Results Actually Tell Us

The separate `experiments/daylight-persistence` branch contains a humidity-adjusted model that performed better on the annual benchmark than the current main-branch model.

| Forecast model | Observed area captured at 10% flight-distance exposure |
|---|---:|
| Original Clean Skies baseline | 52.64% |
| Four-season training | 56.52% |
| All 28 training windows | 57.11% |
| Three-altitude humidity | 58.52% |
| Cloud ice | 60.17% |
| Three-dimensional plume | 61.21% |
| Fixed-pressure downwind plume | 61.53% |
| Experimental upwind model | 62.18% |
| **Experimental upwind + ice-relative humidity** | **63.21%** |
| Google published benchmark | 65.73% |

Sources:

- Historical replay (internal research)
- Daylight persistence research (internal research)

### Can we calculate our false-positive rate?

We can calculate a useful preliminary indicator from the archived fixed-pressure model.

| Benchmark measurement | Result |
|---|---:|
| Total flight distance evaluated | 76,276,381 km |
| Flight distance flagged | 7,627,638 km |
| Total contrail-attributed flight distance | 429,311 km |
| Contrail-attributed distance captured | 276,625 km |
| Attributed distance captured | 64.43% |

The ratio of captured contrail-attributed distance to flagged traffic distance is

$$
\frac{276{,}625}{7{,}627{,}638}=3.63\%
$$

The equivalent ratio across the entire benchmark is approximately 0.56%.

The model therefore concentrates approximately **6.4 times as much attributed contrail distance per flagged kilometer** as the benchmark-wide average.

The remaining approximately 96.37% represents a potential mismatch between flagged traffic and recorded contrail-attributed distance. Calling this the false-positive rerouting rate would be misleading because the benchmark uses aggregated geographic cells, satellite detection has limitations, and individual flights can cross multiple cells.

Most importantly, the project has yet to evaluate the alternative route for every flagged flight.

Underlying benchmark scores (internal research)

## 13. Two Different Ways to Define a False Positive

### Forecast false positive

The model predicts contrail formation where an adequately observed flight segment produces no detectable contrail.

### Intervention false positive

The system recommends and executes a reroute that produces zero or negative net climate benefit after accounting for the original route, alternative route and additional fuel consumption.

For our economic model, the second definition is the most consequential.

For example, a model could correctly forecast a contrail but recommend moving an aircraft into an even more damaging atmospheric region. The forecast would be successful while the intervention would be harmful.

## 14. Estimated False-Positive Costs

Using 200,000 annual reroutes and $120 of direct variable expense per reroute:

| Ineffective reroute share | Ineffective reroutes | Effective reroutes | Direct cost of ineffective reroutes | Direct cost of effective reroutes |
|---|---:|---:|---:|---:|
| 10% | 20,000 | 180,000 | $2.4M | $21.6M |
| 25% | 50,000 | 150,000 | $6M | $18M |
| 50% | 100,000 | 100,000 | $12M | $12M |
| 75% | 150,000 | 50,000 | $18M | $6M |
| 90% | 180,000 | 20,000 | $21.6M | $2.4M |

The additional $12 million program budget is shared across all interventions.

Including additional fuel-related CO₂ damages increases the incremental economic cost of each reroute to **$151.60**.

At a 50% ineffective rerouting rate, the resulting annual wasted expenditure and fuel-related climate damages would total approximately **$15.16 million**, assuming those reroutes produce zero contrail benefit and no additional contrail warming.

This is approximately 0.4% of the central $3.77 billion annual climate exposure.

Some false positives may create additional warming through the alternative route. Those losses could be substantially larger than the fuel expense.

## 15. How Many False Positives Can We Afford?

Suppose each successful intervention prevents an average of five tonnes of climate-equivalent emissions, valued at $500.

Under the same program assumptions:

| Ineffective reroute share | Annual gross climate benefit | Annual net benefit |
|---|---:|---:|
| 10% | $90M | $47.68M |
| 25% | $75M | $32.68M |
| 50% | $50M | $7.68M |
| 75% | $25M | −$17.32M |
| 90% | $10M | −$32.32M |

In this scenario, the program could tolerate approximately **57.7% ineffective reroutes** before reaching economic break-even.

The actual tolerance depends heavily on how much warming each successful intervention prevents.

| Average benefit per successful reroute | Maximum economically tolerable ineffective share |
|---|---:|
| 2 tonnes CO₂e | Program fails to break even |
| 5 tonnes CO₂e | 57.7% |
| 10 tonnes CO₂e | 78.8% |
| 20 tonnes CO₂e | 89.4% |
| 50 tonnes CO₂e | 95.8% |

These are scenario results. The average avoided forcing per successful reroute remains an essential quantity for the project to establish.

---

# C. How Much Better Could Clean Skies Become?

## 16. Where the Project Currently Stands

The research has already demonstrated meaningful improvements in the model's ability to identify contrail-prone locations.

| Improvement | Area-capture gain |
|---|---:|
| Original baseline to fixed-pressure plume | +8.89 percentage points |
| Original baseline to experimental humidity-adjusted model | +10.57 points |
| Experimental model's remaining gap to Google | 2.52 points |

The experimental model captures approximately **96.2% of Google's benchmark area-capture result**.

That is a promising result for an independent research project, particularly given its limited number of historical training windows.

The comparison remains exploratory because the 2024 data have been examined repeatedly during development, and Google's original forecast issuance times remain unverified.

### Realistic research targets

| Development stage | Proposed area-capture target |
|---|---:|
| Current experimental result | 63.21% |
| Near-term independent validation target | 63–66% |
| Competitive research target | 66–70% |
| Longer-term stretch target | 70–75% |

The latter ranges are proposed research objectives. We currently lack the independent evidence needed to forecast whether they are achievable.

## 17. Highest-Priority Model Improvements

### Priority 1 — Increase independent training windows

The current historical model uses approximately:

- 1.74 million flight segments.
- 44,501 satellite matches.
- 28 historical observation windows from 2019–2020.

The immediate opportunity is to increase the variety of weather systems represented during training.

Project Clean Skies should target an initial expansion toward **100 independent weather windows**, followed by 365 or more if learning curves continue to improve.

Each expansion should be tested using identical evaluation dates, forecast cutoffs and model settings.

### Priority 2 — Improve humidity measurements

Teoh et al. found that humidity corrections had the largest influence on global contrail forcing estimates.

The project's experimental humidity correction also improved the annual benchmark from 62.18% to 63.21%.

Recommended additions include:

- Relative humidity with respect to ice.
- Vertically resolved ice supersaturation.
- Humidity bias corrections using aircraft observations.
- Multiple weather forecast ensemble members.
- Duration and depth of ice-supersaturated layers.
- Forecast disagreement and uncertainty measures.

This is the strongest immediate opportunity supported by both the existing results and the published literature.

### Priority 3 — Integrate the persistence model

The separate persistence experiment contains particularly relevant findings.

| Persistence experiment | Result |
|---|---:|
| Weather dates evaluated | 9 |
| Broader tracked cloud families | 593 |
| Screened cases with known one-hour outcomes | 99 |
| Cases persisting to one hour | 18 |
| Survival probability error improvement after 30-minute update | 14.6% |

The 30-minute update showed a promising improvement, although its uncertainty interval included zero.

This model could improve post-flight verification and support development of a preflight persistence estimator trained exclusively on information available before departure.

Project persistence experiments (internal research)

### Priority 4 — Incorporate radiative forcing research

Project Clean Skies should integrate the existing CoCiP implementation available through `pycontrails`, using the published radiation models as the physical foundation.

Additional features should include:

| Feature | Why it matters |
|---|---|
| Contrail optical depth | Strength of radiation interaction |
| Solar zenith angle | Incoming sunlight available for reflection |
| Background cloud coverage | Incremental effect of an additional cloud layer |
| Outgoing longwave radiation | Potential heat retention |
| Surface reflectivity | Strength of additional solar reflection |
| Ice crystal size and concentration | Optical behavior and lifetime |
| Aircraft and engine type | Particle emissions and initial contrail properties |
| Wind shear | Spreading and dilution |
| Tropopause height | Atmospheric stability and persistence |
| Ice water content | Contrail development and radiative properties |

[Pycontrails and CoCiP](https://github.com/contrailcirrus/pycontrails)

### Priority 5 — Predict the alternative route

This may ultimately be the most valuable improvement for reducing unnecessary reroutes.

For each flight, calculate the expected climate impact of:

- The original planned route.
- A route 1,000 or 2,000 feet higher, where feasible.
- A route 1,000 or 2,000 feet lower, where feasible.
- Suitable lateral deviations.

Then calculate the expected net benefit of each alternative.

$$
B_i=EF_{\text{original},i}
-EF_{\text{alternative},i}
-EF_{\text{additional fuel},i}
$$

All terms must use compatible climate metrics and time horizons.

A reroute becomes attractive when its expected climate benefit exceeds its economic cost and satisfies operational constraints.

---

## 18. How Much Could Better Machine Learning Save?

There are two distinct sources of economic value.

### Savings from eliminating unnecessary reroutes

Assuming the system identifies and eliminates unsuccessful interventions while preserving successful ones:

| Unnecessary reroutes eliminated annually | Direct savings | Savings including fuel-related climate impact |
|---|---:|---:|
| 10,000 | $1.2M | $1.52M |
| 20,000 | $2.4M | $3.03M |
| 50,000 | $6M | $7.58M |
| 100,000 | $12M | $15.16M |

### Savings from identifying more high-impact contrails

Using the central U.S. annual climate exposure:

| Additional share of total warming prevented | Additional annual climate value |
|---|---:|
| 0.5 percentage points | $18.8M |
| 1 percentage point | $37.7M |
| 2.5 percentage points | $94.2M |
| 5 percentage points | $188.4M |
| 10 percentage points | $376.9M |

These represent additional warming prevented, which must be measured separately from forecast area capture.

**Improving our ability to identify the most damaging contrails could be substantially more valuable than exclusively minimizing false positives.**

For example, eliminating 20,000 unnecessary reroutes would save approximately $3 million annually. Preventing one additional percentage point of national contrail warming would be worth approximately $37.7 million under the same assumptions.

That supports the original emphasis on effectiveness as the primary objective.

---

# D. Recommended New Scoring System for Project Clean Skies

The current area-capture benchmark should be retained alongside four additional performance metrics.

| Metric | What it measures | Desired improvement |
|---|---|---|
| Contrail area capture | Ability to locate observed contrails | Higher |
| Persistence forecast error | Accuracy of predicted contrail survival | Lower |
| Energy forcing error | Accuracy of predicted climate impact | Lower |
| Ineffective rerouting rate | Frequency of interventions producing no net climate benefit | Lower |
| Net climate benefit per dollar | Economic efficiency of avoidance decisions | Higher |

## 19. The Proposed Primary Climate Metric

### Warming capture at a fixed flight-distance budget

$$
WC_{10}=
\frac{
\sum_{i\in\text{flagged}}
\max(EF_i,0)
}{
\sum_{i\in\text{all}}
\max(EF_i,0)
}
$$

This measures the proportion of estimated positive contrail energy forcing captured by the model when it flags 10% of flight distance.

It would allow us to ask a more consequential question:

> If airlines can only consider changing 10% of their flown distance, how much of the total contrail warming can our system identify?

## 20. Annual Climate Prediction Accuracy

To determine whether the model accurately estimates overall warming, compare predicted weekly energy forcing against independently reconstructed energy forcing.

$$
\text{Normalized absolute error} =
\frac{
\sum_w |\widehat{EF}_w-EF_w|
}{
\sum_w |EF_w|
}
$$

For example, if the model's total absolute weekly errors equal 15% of the reference energy forcing magnitude, it would have a normalized absolute error of 15%.

We could express this as an **85% agreement score**, while retaining the underlying error and uncertainty measurements for scientific reporting.

The reference estimate should incorporate satellite observations, independently reconstructed radiation fields and uncertainty in the physical model.

A separate annual bias calculation would establish whether Clean Skies systematically overestimates or underestimates warming.

---

# E. Overall Conclusion and Research Priorities

The recommendation is to develop Clean Skies into a system capable of estimating the **expected net climate benefit of individual flight-planning decisions**.

The existing formation forecast and persistence research provide a starting point. Published contrail physics and radiative forcing research provide a foundation for estimating warming.

The next development sequence should be:

1. Expand the number of independent, correctly labeled weather windows.
2. Reproduce and independently validate the 63.21% experimental model.
3. Integrate CoCiP's established contrail evolution and radiation calculations.
4. Incorporate optical depth, background radiation and aircraft-specific emissions.
5. Validate aggregate energy forcing against satellite-derived observations.
6. Simulate feasible alternative routes and additional fuel consumption.
7. Measure realized intervention errors and economic returns through controlled operational trials.

Under the central economic scenario developed in this report, the United States could be experiencing approximately **$3.8 billion in annual contrail-related climate costs**.

A $36 million annual avoidance program would become economically attractive at approximately 1.12% mitigation effectiveness after accounting for additional fuel emissions.

The most consequential unanswered question is how much net warming can actually be prevented by operationally feasible reroutes.

**If Clean Skies can reliably help prevent even 5–15% of U.S. contrail warming, the illustrative annual net economic benefit would be approximately $146–523 million.**

That is a sufficiently large potential benefit to justify further research, particularly into energy-weighted forecasting, independent validation and the identification of high-impact flights.