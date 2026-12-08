# We Can Do Better Than a Sky Full of Contrails

AI, a practical change to flight plans, and an incentive worth testing.

A sunny afternoon should not come with a milky layer of airline cloud cover. I think it is ugly. Some of those lingering trails also trap heat. The encouraging part: we can tackle this with planes already flying.

## A thin streak can become a much bigger cloud.

In cold, humid air, aircraft trails can persist and spread. They reflect some sunlight and trap escaping heat; their combined climate effect is warming overall. At night, there is no sunlight to reflect.

![Satellite view of narrow and spreading contrails off Newfoundland, observed by Terra on May 26, 2012.](images/AtlanticOcean_tmo_2012147_lrg.png)

![The same area observed by Aqua nearly two hours later; several contrails have broadened and drifted.](images/AtlanticOcean_amo_2012147_lrg.png)

Off Newfoundland, May 26, 2012: Terra at 14:35 UTC (left); Aqua nearly two hours later (right). Watch the narrow trails broaden and drift. Not an avoidance experiment. NASA / Jeff Schmaltz, LANCE MODIS Rapid Response Team, Goddard Space Flight Center. [Source](https://science.nasa.gov/earth/earth-observatory/the-evolution-of-a-contrail-78154/)

## Target the flights that matter most.

The opportunity is concentrated. This does not mean we can identify every problem flight perfectly tomorrow. It means better targeting could make a small number of adjustments count for a lot.

![Two bars show the same flight subset: 2.7 percent of flights and 80 percent of modeled global net contrail energy forcing in 2019.](images/01_target_the_impact.png)

Teoh et al. (2024): 2.7% of flights accounted for 80% of modeled net contrail energy forcing in 2019. This measures accumulated heating effect, not a measured avoidance benefit.  [Source](https://acp.copernicus.org/articles/24/6071/2024/)

## This is a seriously cool use of AI.

Google combines weather data, satellite observations, flight information, machine learning and atmospheric physics to help answer a useful question: where should this aircraft fly? The impressive part is turning all that data into a decision a dispatcher can use.

![Machine learning estimates contrail probability and atmospheric physics estimates impact. Their outputs guide flight planning; satellite observations help check the results.](images/02_data_to_decision.png)

Simplified from Google’s forecast documentation: machine learning estimates contrail probability; the CoCiP physics model estimates climate impact. Observations help train and evaluate the system.  [Source](https://developers.google.com/contrails/v1/forecast-description)

## The plane stays the same. The route gets smarter.

Sometimes avoiding the wrong layer of air takes a modest altitude change. The right adjustment depends on weather, aircraft performance and airspace. Crew and air traffic control retain authority; added fuel belongs in the climate calculation.

![An illustrative route descends from 35,000 to 33,000 feet before a cold humid layer, passes below it, and climbs back afterward.](images/03_change_the_altitude.png)

Illustration only, not an operational flight plan. Cambridge’s Aviation Impact Accelerator describes altitude changes of around 2,000 feet as one possible approach.  [Source](https://www.cisl.cam.ac.uk/news/cambridge-university-launches-first-uk-focused-policy-proposal-reducing-contrails)

## The trials are promising. Adoption matters.

The larger American Airlines study shows both the opportunity and the work ahead. Getting a useful forecast into routine operations—and getting the plan flown—matters.

![Observed contrail rate fell 11.6 percent in 1,232 eligible assigned flights, and 62 percent in the 112-flight subgroup that followed the plan. Confidence intervals are 2.1–20.3 and 47.1–75.3 percent respectively.](images/04_what_the_trial_found.png)

Sankar et al. (2026). Metric: satellite-observed contrail distance per flight distance. The 62% result is a selected subgroup, not the whole program. No significant fuel difference was detected; that does not establish zero added fuel.  [Source](https://jecats.copernicus.org/articles/1/6/2026/)

## Give airlines a reason to make the adjustment.

My proposal: test a targeted tax credit for qualifying avoidance actions. Use standardized records to verify the action, then independently assess whether the program delivers a net climate benefit. Keep the reward understandable, the budget bounded and the results public.

![Proposed process: recommend a qualifying adjustment, fly the approved plan, record trajectory and fuel, and accumulate qualifying actions toward an annual airline tax credit. Independently evaluate net climate benefit.](images/05_make_action_worthwhile.png)

Flight records show what happened. Estimating the climate benefit also requires a comparison with what would otherwise have happened, accounting for fuel and uncertainty. 

## You can help build this.

Google shares research code, demonstrations and public datasets; its repository accepts reviewed contributions. Contrails.org, a separate collaborator, runs ContrailBench to test forecasts against observations. Better models and honest evaluation can move this forward.

- [Google research code](https://github.com/google-research/google-research/tree/master/contrails)
- [Google public datasets](https://sites.research.google/gr/contrails/public-datasets/)
- [Contribution guidelines](https://github.com/google-research/google-research/blob/master/CONTRIBUTING.md)
- [ContrailBench](https://bench.contrails.org/)

This will not erase aviation’s CO₂ emissions or every hazy sky. It is a practical way to address avoidable warming. And fewer aircraft trails washing out a beautiful afternoon? I will take that too.
