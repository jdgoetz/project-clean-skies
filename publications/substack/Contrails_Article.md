<!-- Editable article. Keep each text marker; it anchors that passage around the images and charts. -->

<!-- text: text-001 -->
Aviation & the sky above us

<!-- text: text-002 -->
# We can do better than a sky full of contrails.

<!-- text: text-003 -->
Google’s machine-learning research, Operation Blue Skies, and the practical case for making better flight plans worth the effort.

<!-- text: text-004 -->
A clear blue sky is a pretty good thing. It should not be controversial to want more of it.

<!-- text: text-005 -->
Yet on some days, a handful of aircraft trails spreads into a milky veil. The blue gets washed out. The light turns flat. Personally, I think it is ugly: a beautiful afternoon gets a layer of airline cloud cover that nobody on the ground asked for.

<!-- text: text-006 -->
White trails and spreading high cloud above an otherwise sunny landscape. Photograph supplied for this draft. [Image notes](#image-notes)

<!-- text: text-007 -->
You do not have to put climate change at the top of your political priorities to find that annoying. But the climate part makes the case stronger: persistent contrails contribute to warming, and researchers are finding ways to prevent some of them with aircraft already in service.

<!-- text: text-008 -->
The intervention can be surprisingly ordinary. Give dispatchers a useful forecast. Fly through a different layer of air. Check the result. Make the adjustment worth doing.

<!-- text: text-067 -->
Cleaner fuels, better engines and new aircraft all belong in aviation’s climate strategy. But there is an opportunity here that can work with the fleet already flying: change where an aircraft passes through the atmosphere. We can pursue that while the longer-term work continues.

<!-- text: text-058 -->
The aircraft already exists.
*The better flight plan is the opportunity.*

<!-- text: text-009 -->
## That white streak does not always stay a streak.

<!-- text: text-010 -->
Contrails are clouds of ice crystals. Aircraft exhaust mixes with very cold air; under sufficiently humid conditions, the crystals can persist and the trail can spread into cirrus. In drier air, a streak may disappear within minutes. The [Met Office explains](https://www.metoffice.gov.uk/blog/2026/operation-blue-skies-advancing-weather-intelligence-for-aviation-) why small differences in altitude can produce very different outcomes.

<!-- text: text-101 -->
**The same cloud affects heat in two directions.** Ice crystals can reflect sunlight and impede outgoing heat; at night, only the heat-trapping side remains. Original graphic: [Google Research](https://sites.research.google/gr/contrails/).

<!-- text: text-068 -->
Those clouds do two things at once: reflect some incoming sunlight and reduce the escape of Earth’s heat to space. The combined effect of contrails is warming overall, although individual trails differ. At night, there is no incoming sunlight to reflect. [Google’s introduction](https://sites.research.google/gr/contrails/) lays out that heat balance. Its [Operation Blue Skies announcement](https://blog.google/innovation-and-ai/models-and-research/google-research/blue-skies/) puts warming contrails at roughly one-third of aviation’s total climate impact.

<!-- text: text-011 -->
Natural cirrus exists too, and the cloudiest-looking sky is not necessarily the most warming. The target is the **avoidable climate impact**. A little more blue sky would be a welcome extra.

<!-- text: text-069 -->
This also gives the intervention a different timescale from cutting CO₂. A persistent contrail lasts hours, while carbon dioxide can influence the climate for far longer. Preventing an avoidable cloud can reduce near-term warming; it does not cancel the flight’s carbon emissions.

<!-- text: text-102 -->
**A large piece of the aviation climate problem.** Google’s graphic uses 100-year CO₂-equivalent accounting (GWP100), citing Lee et al. (2021). Its 35.3% is a share of aviation’s impact under that metric—not all global warming or a measured reduction from avoidance. [Source: Google Research](https://sites.research.google/gr/contrails/).

<!-- text: text-012 -->
## A small share of flights carries a large share of the impact.

<!-- text: text-013 -->
That concentration is what makes this worth pursuing. We do not need to change every flight to make meaningful progress.

<!-- text: text-014 -->
### A small target. A large share of the heating.

<!-- text: text-015 -->
Global 2019 modeling result, [Teoh et al. (2024)](https://acp.copernicus.org/articles/24/6071/2024/). The two percentages have different denominators. This is a retrospective finding, not a guarantee that tomorrow’s highest-impact flights can all be identified or rerouted.

<!-- text: text-016 -->
## Google’s research deserves more attention.

<!-- text: text-017 -->
The impressive part is the work behind the forecast. Google’s researchers labeled tens of thousands of satellite images, trained computer-vision models to recognize contrails, and developed methods to connect observed trails with the flights that produced them. That turns something we can see in the sky into something a model can learn from. [Project Contrails](https://sites.research.google/gr/contrails/) describes that effort.

<!-- text: text-070 -->
The difficulty is that the troublesome air is patchy and changes with the weather. An altitude change made blindly could burn extra fuel without preventing much warming. The useful forecast has to say where an adjustment is worth considering—and arrive while the flight plan can still change.

<!-- text: text-018 -->
### See the trails

<!-- text: text-019 -->
Satellite imagery and flight matching create observed examples.

<!-- text: text-020 -->
### Learn the conditions

<!-- text: text-021 -->
Machine learning predicts where contrails are likely to form.

<!-- text: text-022 -->
### Choose a better path

<!-- text: text-023 -->
Combine the forecast with climate impact and operating constraints.

<!-- text: text-024 -->
Predict where a cloud might form—
while there is still time to avoid it.

<!-- text: text-025 -->
The forecasting model is a neural network using weather features such as humidity, temperature, wind and cloud conditions. Alongside it, the physics-based **CoCiP** model estimates how a contrail develops and how much climate impact it could have. Combining probability with impact helps planners prioritize the changes that matter. [Google’s technical description](https://developers.google.com/contrails/v1/forecast-description) explains the pairing.

<!-- text: text-026 -->
That is what makes the machine learning so interesting: satellite imagery, weather, flight data and atmospheric physics feed into a specific physical action. The plane stays a plane. Better information changes the decision about where to fly it.

<!-- text: text-027 -->
## Sometimes, the useful change is altitude.

<!-- text: text-028 -->
A small climb or descent can take an aircraft around a contrail-prone layer. The actual maneuver depends on the weather, aircraft performance and airspace, with crew and air traffic control retaining authority.

<!-- text: text-029 -->
### A different layer of air. The same destination.

<!-- text: text-030 -->
An altitude change of around 2,000 feet is one example discussed in [Cambridge’s policy research](https://www.cisl.cam.ac.uk/news/cambridge-university-launches-first-uk-focused-policy-proposal-reducing-contrails). The useful adjustment depends on the conditions; it is not a universal prescription.

<!-- text: text-031 -->
## There are real flight trials behind this.

<!-- text: text-032 -->
Google and American Airlines’ early public report described 70 test flights, a 54% reduction in contrails and roughly 2% extra fuel on the avoidance flights. Those results made a strong case for a larger test inside ordinary airline operations. The fuel figure describes the adjusted flights, not an entire airline’s annual fuel bill.

<!-- text: text-033 -->
A [larger study published in November 2026](https://jecats.copernicus.org/articles/1/6/2026/) did that. It also showed why getting the plan flown matters:

<!-- text: text-034 -->
### Promising results. An operational gap.

<!-- text: text-035 -->
Rate means satellite-observed contrail distance per flight distance. Orange lines show 95% confidence intervals. The subgroup was not a second randomized arm; 62% is not the whole program’s result. [Sankar et al. (2026)](https://jecats.copernicus.org/articles/1/6/2026/).

<!-- text: text-036 -->
The study did not detect a statistically significant fuel difference in the flights following the plans. That is encouraging, but it does not establish zero extra fuel. A useful program must count both avoided contrail warming and any added emissions.

<!-- text: text-071 -->
The gap between the American trial’s overall and adherence results also makes an operational point: a useful recommendation has to become a flown route. Dispatch workload, software, crew decisions and available airspace all matter. Paying for fuel alone will not fix a forecast that arrives too late or a plan that cannot be cleared.

<!-- text: text-072 -->
The work is spreading. In September 2026, [Cathay Pacific and Google announced further trials](https://news.cathaypacific.com/cathay-pacific-and-google-partner-to-research-and-trial-ai-powered-contrail-avoidance) after more than 80 flights followed avoidance routes, with Google estimating roughly 40% less contrail warming. Cathay also described putting forecasts into its Electronic Flight Folder through onboard connectivity. That is an encouraging example of getting research into the tools crews actually use.

<!-- text: text-073 -->
## Operation Blue Skies takes this beyond one airline.

<!-- text: text-074 -->
Announced in August 2026, [Operation Blue Skies](https://blog.google/innovation-and-ai/models-and-research/google-research/blue-skies/) moves the experiment into coordinated air traffic management across Shanwick airspace in the eastern North Atlantic. The [planned trial windows](https://www.metoffice.gov.uk/blog/2026/operation-blue-skies-advancing-weather-intelligence-for-aviation-) are the winters of 2026–27 and 2027–28. This is a program to test operations at airspace scale, with results still to establish.

<!-- text: text-075 -->
The idea at a glance: stop making the unwanted cloud. Illustration supplied from the Operation Blue Skies coverage; the dashed cutoff is illustrative, not a measured before-and-after trial result.

<!-- text: text-076 -->
The partnership matters as much as the model. Google provides forecasting and satellite analysis; NATS handles the air traffic operation; Contrails.org supports forecast assessment and trial design; the Met Office contributes weather expertise; and Imperial College London and Cambridge evaluate outcomes. Google also reports a £1.4 million in-kind contribution of research, engineering and computing.

<!-- text: text-077 -->
That is the practical promise: forecasting, flight clearance and independent evaluation working together. It is a much stronger test of usefulness than a model producing an impressive score on its own.

<!-- text: text-078 -->
## A roadmap worth putting to work.

<!-- text: text-079 -->
Cambridge’s [UK policy brief](https://www.cisl.cam.ac.uk/sites/default/files/contrails-policy-brief.pdf) joins the pieces: make reliable contrail forecasts widely available, equip flight-planning software to find avoidance routes, and use airspace fees and rebates to make those routes worth flying. It proposes trials followed by incentives and international expansion, with safety taking priority and climate results assessed across groups of flights. Its analysis puts avoidance below US$25 per tonne of CO₂-equivalent warming—a modeled estimate. This is a proposed roadmap, not an adopted UK requirement.

<!-- text: text-103 -->
Timeline excerpt from Figure 4, [Aviation Impact Accelerator, University of Cambridge (2026)](https://www.cisl.cam.ac.uk/sites/default/files/contrails-policy-brief.pdf). Cropped to the phases panel; proposed dates. [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). Click to enlarge.

<!-- text: text-080 -->
The legal groundwork is developing too. [*Finch*](https://www.supremecourt.uk/cases/press-summary/uksc-2022-0064) required assessment of downstream emissions from an oil project; the [Luton Airport case](https://www.judiciary.uk/wp-content/uploads/2025/12/Luton-and-District-Association-for-the-Control-of-Aircraft-Noise-v-Secretary-of-State-for-Transport-and-another.pdf) brought aviation’s non-CO₂ effects into scrutiny but accepted qualitative assessment. Neither requires airlines to avoid contrails. The policy case stands on the research and the practical opportunity.

<!-- text: text-038 -->
**The US could be more proactive about building its part now.** Give the FAA and weather agencies a clear coordinating mandate, fund shared forecasts and airline trials, and test a targeted credit or payment for documented avoidance actions. Keep the recommendation, actual route and fuel data; evaluate net climate benefit independently across the program. Count integration and extra fuel, protect safety exceptions, and publish results before scaling. That is my proposed US adaptation—not an existing benefit.

<!-- text: text-049 -->
**Anyone with data expertise has a way in.** Google’s public code and datasets, and the independent ContrailBench project, offer starting points for better machine-learning models, data pipelines and validation. ContrailBench’s [posted research questions](https://github.com/contrailcirrus/contrail-bench/issues) include geographic performance and pre-existing cirrus. Reproduce a baseline, test improvements on unseen conditions, and make the results easy for others to inspect.

<!-- text: text-048 -->
## Places to contribute.

<!-- text: text-059 -->
Google’s contrails research folder

<!-- text: text-060 -->
Code and demonstrations in `google-research/google-research`.

<!-- text: text-061 -->
Google’s public datasets

<!-- text: text-062 -->
OpenContrails, flight attribution and satellite-derived irradiance resources.

<!-- text: text-063 -->
How Google research contributions work

<!-- text: text-064 -->
Reviewed pull requests and a contributor license agreement.

<!-- text: text-065 -->
ContrailBench, from Contrails.org

<!-- text: text-066 -->
A separate collaborator’s framework for testing forecasts against real observations.

<!-- text: text-097 -->
## A practical reason to look up.

<!-- text: text-098 -->
Contrail avoidance does not erase aviation’s CO₂ emissions. It addresses another source of warming, with an intervention that can sometimes use the fleet we already have. Researchers, software developers, airlines, air traffic services and policymakers each have something concrete to contribute.

<!-- text: text-051 -->
We should improve the models, fly the trials, publish the results and reward verified progress. We can take uncertainty seriously and still get on with this. And if the result includes fewer sprawling aircraft trails washing out a beautiful blue sky, I will happily count that as another reason to move.

<!-- text: text-052 -->
The ground photograph was supplied for this draft. Its date, location and original credit have not been established here. It illustrates trails and cloud, not a measured 80% sky-cover figure or proof that every visible cloud came from an aircraft.

<!-- text: text-053 -->
The lead photograph is shown in its original proportions. Opening it reveals the full supplied image. No clouds, sunlight or trails have been added or altered. The 80% in the concentration chart is a study’s modeled share of contrail energy forcing, not a share of the visible sky.

<!-- text: text-054 -->
For a documented time sequence, NASA recorded these views of the same region off Newfoundland on May 26, 2012:

<!-- text: text-055 -->
Credit: NASA / Jeff Schmaltz, LANCE MODIS Rapid Response Team, Goddard Space Flight Center. [The Evolution of a Contrail](https://science.nasa.gov/earth/earth-observatory/the-evolution-of-a-contrail-78154/). This is cloud evolution, not an avoidance experiment.

<!-- text: text-056 -->
The concentration graphic uses the paper’s specific 2019 result (2.7% of flights / 80% of net contrail energy forcing). The trial graphic preserves its distinct populations and uncertainty intervals. Contrail distance, energy forcing and temperature change are different quantities.

<!-- text: text-057 -->
The two blue explainer graphics are original Google Research artwork, reproduced without pixel edits and linked to Project Contrails. The climate-impact graphic uses GWP100 CO₂-equivalent accounting; it should not be confused with the energy-forcing metric in the targeting chart. The suggested US credit or payment pilot is the author’s proposal. Contrail avoidance complements reductions in aviation’s CO₂ emissions.

<!-- text: text-099 -->
Legal and policy note: Finch [2024] UKSC 20 concerned environmental assessment of an oil project. The Luton discussion refers to [2025] EWHC 3206 (Admin), paragraphs 113–129, including the court’s rejection of the non-CO₂ ground. A later [Supreme Court permission application](https://www.supremecourt.uk/cases/uksc-2026-0089) concerned an extension-of-time appeal and was refused in July 2026; that was not a new merits ruling requiring contrail avoidance. The Cambridge roadmap is a proposal and Operation Blue Skies is a trial program.

<!-- text: text-100 -->
The Operation Blue Skies graphic was supplied for this draft and identified as coming from the linked [Google announcement](https://blog.google/innovation-and-ai/models-and-research/google-research/blue-skies/). Its pixels have not been edited. It is used as an explanatory illustration, not evidence that the pictured aircraft participated in the trial.
