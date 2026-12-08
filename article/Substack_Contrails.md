# We Can Do Better Than a Sky Full of Contrails

*AI, a surprisingly practical aviation fix, and a tax incentive worth testing.*

A clear blue sky is a pretty good thing. It should not be controversial to want more of it.

Yet on some days, what starts as a handful of white aircraft trails spreads into a milky veil. Personally, I think it is ugly. A beautiful afternoon gets a layer of airline cloud cover that nobody on the ground asked for.

You do not have to put climate change at the top of your political priorities to find that annoying. But the climate part makes the case considerably stronger: some of those lingering trails trap heat, and researchers are finding ways to prevent them using aircraft already in service.

The intriguing part is how ordinary the intervention can be. Change a flight's altitude through the right stretch of air. Give dispatchers useful forecasts. Check the results. Make the adjustment financially worthwhile.

There is serious science behind choosing the right stretch of air. There is also a practical opportunity here that deserves more attention.

## The clouds that come with the flight

Contrails are clouds of ice crystals. Under sufficiently cold, humid conditions, aircraft exhaust can help create trails that persist and spread into cirrus. They reflect some sunlight, but they also reduce the escape of Earth's heat to space. Their combined climate effect is warming overall; an individual contrail can have a different balance. At night, there is no incoming sunlight to reflect. [Google's Project Contrails explanation](https://sites.research.google/gr/contrails/) gives a useful introduction.

That distinction matters. A short streak that disappears quickly is different from a persistent cloud that spreads for hours. Natural cirrus exists too, and the ugliest-looking sky is not automatically the sky causing the most warming. Clearer skies are a potential additional benefit, not a promise that an aviation program will remove every hazy afternoon.

The warming is also concentrated. A [global modeling study covering 2019–2021](https://acp.copernicus.org/articles/24/6071/2024/) estimated that roughly 2% of flights accounted for about 80% of annual contrail energy forcing. That is a powerful reason to target interventions. It is a retrospective model result, however, not a list of tomorrow's problem flights handed to an airline with perfect certainty.

Finding those flights in advance is where the technology gets interesting.

## What Google is actually building

Google's system combines machine learning with atmospheric physics. The machine-learning component uses weather features and satellite-based examples to estimate where persistent contrails are likely to form. A physics model, CoCiP, estimates how contrails develop and how much climate impact they could have. The system combines likelihood and impact to make forecasts useful for flight planning. [The technical description](https://developers.google.com/contrails/v1/forecast-description) explains that combination.

In practical terms, it is a forecast of where flying an aircraft could create a particularly undesirable cloud. Dispatchers can consider a different flight level or route, subject to the same safety and operational constraints that already shape flight plans.

That is a compelling use of AI: satellite imagery, weather, flight data, and physics brought together to inform a specific physical action. The plane stays a plane. The useful change is better information about where to fly it.

Google and American Airlines' first reported trial involved 70 flights and found 54% fewer contrails among the avoidance flights, with roughly 2% extra fuel on those flights. Google's estimate of a smaller fleet-wide penalty was an extrapolation, not a measurement across an entire airline.

A larger study, [published in November 2026](https://jecats.copernicus.org/articles/1/6/2026/), tested avoidance within normal flight-planning workflows. It reported an 11.6% reduction in observable contrail formation across the group eligible for avoidance and a 62% reduction among the 112 flights that followed the avoidance plan. Those are different results with different denominators; the stronger number should not be presented as what the entire airline achieved.

The study did not find a statistically significant fuel difference for the flights following the avoidance plans. That is encouraging, but it does not prove the fuel penalty is exactly zero. Forecast quality, operational uptake, and better measurement of the tradeoff all remain important.

The work is expanding. [Cathay Pacific announced further trials with Google](https://news.cathaypacific.com/cathay-pacific-and-google-partner-to-research-and-trial-ai-powered-contrail-avoidance), following more than 80 avoidance flights with an estimated 40% reduction in contrail warming. [Operation Blue Skies](https://www.nats.aero/news/operation-blue-skies-takes-off-landmark-oceanic-airspace-trial-to-test-ai-driven-contrail-avoidance/) brings researchers and air traffic management together for North Atlantic testing planned across the winters of 2026–2027 and 2027–2028.

There is enough evidence to make this worth pursuing seriously. We do not need to pretend that every remaining problem has already been solved.

## People can help build this

Some of this research is unusually accessible. Google publishes [datasets](https://sites.research.google/gr/contrails/public-datasets/), [API documentation](https://developers.google.com/contrails), and [research code and demonstrations](https://github.com/google-research/google-research/tree/master/contrails). Its research repository accepts proposed fixes and additions through reviewed pull requests.

Contrails.org is a separate research collaborator. Its [PyContrails library](https://github.com/contrailcirrus/pycontrails) supports aircraft, emissions, and climate modeling. Its [ContrailBench project](https://bench.contrails.org/) compares forecasts against observations from satellites, instrumented aircraft, and weather balloons. These projects have related purposes, but they are not all Google's repository.

There are concrete opportunities. ContrailBench has an [open request for geographic performance analysis](https://github.com/contrailcirrus/contrail-bench/issues/7): show where forecasts perform well and where observations are too sparse to support conclusions. Another [posted question concerns existing cirrus](https://github.com/contrailcirrus/contrail-bench/issues/6) and whether it changes forecast performance.

There is also room to investigate more ambitious machine-learning improvements. A useful project would begin with a documented limitation, reproduce the existing baseline, and test whether a new approach improves performance on genuinely unseen conditions. Better probability calibration, persistence prediction, or handling of obscured observations are research directions to investigate—not claims that a particular maintainer has asked for our proposed model.

The aim should be effectiveness: prevent more warming, miss fewer important events, and know when a model is uncertain. An attractive dashboard is useful when it exposes those results. It cannot substitute for them.

## Make the useful adjustment worth doing

Here is the policy proposal: a targeted credit against an airline's annual tax bill for qualifying contrail-avoidance interventions, backed by a consistent evidence process.

An airline should not have to volunteer indefinitely to absorb the cost of a public benefit. If a small operational change produces a credible net climate improvement, there is a reasonable case for helping pay for it.

Refundability would be one design option so the incentive could still matter when an airline has little current income-tax liability. That would need to be specified in a newly authorized program. This is a proposal for policy design, not a claim that an existing tax provision already pays for these flights.

Start with a bounded pilot: participating airlines, approved methods, a spending ceiling, transparent evaluation, and an end date that forces a review of results. Keep the reward understandable. One possible formula would reimburse approved incremental costs and a modest administration allowance, capped both per flight and by the conservatively estimated climate benefit.

For illustration only, 100,000 qualifying interventions averaging $150 in support would total $15 million before program administration and evaluation. That arithmetic is simple. Whether those intervention counts and payments are appropriate requires actual airline data. We should calculate the budget from a pilot instead of treating an attractive national estimate as established fact.

## The paperwork can mostly be data

Before departure, retain the ordinary flight plan, the forecast available when the decision was made, and the proposed avoidance adjustment. After the flight, retain the actual trajectory and relevant fuel information. Link them with a stable flight identifier and the versions of the models used.

An altitude record establishes what the aircraft did. It does not, by itself, establish what would have happened without the incentive. The ordinary plan needs to be recorded before the avoidance recommendation is accepted, and the benefit assessment must account for extra fuel and uncertainty. A satellite failing to see a contrail is not always proof that no contrail existed.

Those are manageable design requirements. Standardized data intake can do most of the repetitive work, with exceptions going to review. Qualifying assessments can accumulate in an airline-level ledger, then support an annual claim. Credits should not be issued twice for the same benefit, and corrected assessments should leave a visible audit trail.

This is why the engineering matters as much as the headline. Useful forecasts have to reach dispatchers while they can still change a plan. Useful evidence has to survive long enough for the result to be checked. The research, airline operations, and incentive accounting can share identifiers and records while retaining distinct responsibilities.

## A practical reason to look up

Contrail avoidance does not erase aviation's carbon dioxide emissions. It addresses another source of warming, with an intervention that can sometimes be made using the fleet we already have.

That is worth being enthusiastic about. So is the fact that researchers, software developers, airlines, and policymakers can all contribute something concrete.

We should improve the models, test the interventions, publish the results, and reward verified progress. We can take the remaining uncertainty seriously while still moving.

And if the result includes fewer sprawling aircraft trails washing out a beautiful blue sky, I will happily count that as another reason to get on with it.
