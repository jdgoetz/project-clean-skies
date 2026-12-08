# A Better Flight Plan for a Bluer Sky

AI can help airlines avoid heat-trapping contrails. Let’s make it worth their while.

You know the kind of day: bright sun, a deep blue sky, then a few white lines overhead. Some disappear. Others spread until the sky starts looking washed out.

Those lingering aircraft trails can become cirrus clouds, and their effect goes beyond the view. They can trap heat. And, yes, I’ll say it: a sky full of smeared-out contrails can be ugly. Wanting a sunny day to stay blue is a perfectly reasonable bonus reason to care.

The bigger reason is that we have a practical way to prevent some of this warming with aircraft already flying today. Better forecasts can tell flight planners when a modest route or altitude adjustment would help. Google and its partners have already tested that idea on commercial flights.

That deserves much more attention. So does a straightforward policy question: if we want airlines to make a beneficial change that costs them money or staff time, why not help cover the cost?

## The cloud matters as much as the line

Contrails are clouds of ice crystals. In sufficiently cold, humid air, they can persist and spread. [NASA’s satellite observations](https://science.nasa.gov/earth/earth-observatory/the-evolution-of-a-contrail-78154/) show that transformation: a narrow streak can grow into a much broader cloud. This does not mean every cirrus cloud overhead came from a plane.

The climate physics runs in two directions. These clouds reflect some incoming sunlight, which cools, while also reducing the escape of heat, which warms. At night, the sunlight-reflecting benefit disappears. Across aviation, the net contrail effect is warming. Google’s [Project Contrails overview](https://sites.research.google/gr/contrails/) puts it at roughly a third of aviation’s climate impact, drawing on the IPCC. The precise share depends on the metric and time horizon; it is a major contribution either way.

That distinction matters for the solution. We should target flights likely to create strongly warming contrails. A campaign to erase every white line would be a poor substitute for climate-aware flight planning.

## Sometimes the useful change is surprisingly small

The same aircraft can encounter very different contrail conditions at different altitudes. Avoid the relevant cold, humid layer, and a persistent trail may never form. A [November 2026 Cambridge policy proposal](https://www.cisl.cam.ac.uk/news/cambridge-university-launches-first-uk-focused-policy-proposal-reducing-contrails) describes adjustments of around 2,000 feet in many cases. That is an example of the opportunity, not a universal prescription to climb or descend.

![Schematic of an illustrative flight descending from 35,000 to 33,000 feet before a humid layer and returning afterward.](figures/01_altitude_schematic.png)

*An illustrative altitude change can avoid a contrail-prone layer. Actual conditions, aircraft performance and air traffic clearance determine the usable route.*

The opportunity is also concentrated. A [global modeling study of 2019 flights](https://acp.copernicus.org/articles/24/6071/2024/) estimated that about 2.7% of flights accounted for 80% of annual net contrail energy forcing—a measure of their accumulated heating effect. That is a retrospective estimate, not a guarantee that tomorrow’s forecast will identify every high-impact flight. But it gives us a powerful reason to target the worst cases.

![Two percentage bars show that 2.7 percent of flights accounted for 80 percent of modeled net contrail energy forcing in 2019.](figures/02_targeted_opportunity.png)

*The case for selective intervention. This is a modeled global result for 2019, not a measured avoidance rate or a promise about every airline.*

## Google’s work is seriously cool

Think about the data problem here. A satellite sees an evolving cloud. A flight record says where an aircraft was. Wind moves the cloud away from that original path. Weather data describes the atmosphere imperfectly. Researchers have to connect those pieces, learn which conditions matter, and turn the result into guidance someone can use before a flight.

Google Research, American Airlines and Breakthrough Energy brought those ingredients together in [their early work](https://blog.google/innovation-and-ai/technology/ai/ai-airlines-contrails-climate-change/). Computer vision helps identify contrails; forecasting helps anticipate them. Flight-planning software can then weigh avoidance alongside other operational needs.

This is an excellent use of AI: a hard measurement problem connected to a specific decision, followed by a way to check what happened. The impressive part is the whole chain from observations to action.

The next step was getting that guidance into tools people already use. In [Google’s March 2026 update](https://blog.google/innovation-and-ai/models-and-research/google-research/contrail-avoidance-research/), forecasts were integrated into American’s planning software for a trial involving about 2,400 transatlantic flights. Flights that followed the avoidance plans showed a 62% lower contrail-formation rate than controls.

The [peer-reviewed paper, published in November](https://jecats.copernicus.org/articles/1/6/2026/jecats-1-6-2026.html), adds crucial context: that result came from 112 flights. Across all 1,232 flights assigned to the avoidance-eligible group, the reduction was 11.6%. Its “formation rate” measures satellite-observed contrail distance relative to flight distance. The trial ran from January to May 2025.

![Observed contrail-rate reductions were 11.6 percent in the full eligible group and 62 percent in the subgroup that followed avoidance plans, with confidence intervals shown.](figures/03_trial_results.png)

*The broader result includes incomplete uptake. The 112-flight subgroup is selected by adherence, so the two bars are not separate randomized experiments.*

That gap is a useful implementation lesson. A good forecast still needs a usable interface, dispatcher time, pilot understanding and a workable clearance. The study documents workflow and operational barriers; it does not establish that fuel cost alone explains low uptake. It also found no statistically significant fuel-use difference between the main comparison groups, which is different from proving avoidance is free.

The work is expanding. In September 2026, [Google reported early results with Cathay Pacific](https://blog.google/innovation-and-ai/models-and-research/google-research/contrail-avoidance-ultra-long-haul-flights/): more than 80 flights followed avoidance routes, with an estimated roughly 40% reduction in contrail warming impact. That is a partner-reported estimate with a different metric and setting, not another bar to casually stack beside “62%.”

## Make the better choice worth making

Here is the policy I would like to see: a capped federal pilot that pays airlines a standardized amount when an eligible flight follows an approved contrail-avoidance plan.

The payment could eventually take the form of a refundable tax credit. [Refundability](https://www.irs.gov/credits-deductions/individuals/refundable-tax-credits) means value need not stop when tax liability reaches zero; Congress would have to create that treatment for this proposal. A funded demonstration program is another route. Either way, the goal is to make participation worthwhile, including integration and staff effort as well as fuel.

Keep the flight-level process understandable. Before departure, an approved forecasting system identifies a worthwhile opportunity and records the recommended route. Afterward, the operator supplies trajectory records, which are checked against the approved plan. A qualifying flight earns the scheduled payment.

We do not need to turn every flight into a courtroom argument about whether its crew might have chosen that altitude anyway. An early adoption program can deliberately reward verified compliance, including some flights that would have complied without the incentive. That is a design choice—and its cost should be measured openly.

The essential distinction is between checking the route and checking the climate result. A track shows where the aircraft flew. It cannot show the cloud that would have formed on an unflown route. Independently evaluated trials, satellite observations and climate models should test the program’s overall results, including extra fuel and forecast errors. If a method underperforms, change it.

Air traffic controllers and crews retain their normal authority. A safety-driven deviation should never become a reason to pressure someone to continue an avoidance maneuver.

## Affordable is a case to demonstrate

[Google’s early estimate](https://sites.research.google/gr/contrails/) put avoidance costs around $5–$25 per tonne of CO₂-equivalent. That is promising, but it is an estimate, and converting short-lived contrail effects into CO₂-equivalent depends on the accounting method. It is not a nationwide price quote.

We can still make the budget concrete. Suppose a pilot funds 10,000 qualifying flights at an average $500 each. That is $5 million in payments, before software, training, administration and independent evaluation. Those are illustrative assumptions, not measured industry costs. A pilot would reveal which payments actually change behavior and what benefit they buy.

Nor should we pretend existing aviation taxes are spare cash. The [Airport and Airway Trust Fund](https://www.faa.gov/about/budget/aatf) supports airports, air traffic control and other FAA work. A serious proposal needs an explicit funding decision. It should stand on its expected value without hand-waving away the budget.

Contrail avoidance also needs sustained use. Avoiding short-lived clouds can reduce near-term warming, but it does not remove accumulated CO₂. [Recent climate modeling](https://www.nature.com/articles/s41467-026-68784-8) makes a strong case for acting promptly while continuing long-term emissions reductions. The extra fuel belongs in that calculation every time.

## You can actually explore the work

For people who work with data, Google’s [public datasets page](https://sites.research.google/gr/contrails/public-datasets/) is a great starting point. It links OpenContrails, flight-attribution data and example notebooks, including a [flight-attribution notebook on GitHub](https://github.com/google-research/google-research/blob/master/contrails/demos/read_flight_attribution_dataset.ipynb). There is also a [Contrail Explorer](https://contrails.webapps.google.com/) and a [Contrails API](https://developers.google.com/contrails).

The API’s data is offered without charge, but reuse terms differ by product: forecasts have a CC BY license; attribution and detection products have noncommercial restrictions. Publicly accessible does not mean unrestricted for every purpose.

For an explicit invitation to contribute, [ContrailBench](https://bench.contrails.org/) is especially useful. This separate Contrails.org project publishes evaluation code and datasets and invites suggestions, forecasts and observational data through GitHub issues. Testing competing forecasts and exposing their weaknesses is exactly the kind of work that can make this approach more trustworthy.

We have enough evidence to take implementation seriously. Put the guidance into flight planning. Help pay for useful adoption. Publish the results. Improve what fails and expand what works.

We spend plenty of time imagining the aircraft of the future. Some of the next climate gains may come from giving today’s aircraft a better flight plan. A little less heat trapped overhead—and, occasionally, a little more blue sky—is a good reason to get moving.

*Research checked through December 4, 2026. The incentive program described here is a proposal.*
