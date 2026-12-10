# How much of the Google gap varies by season?

On the same 363 dates, the cloud-ice tree captured 60.17% of observed area and the interpolated Google curve captured 65.73% at a 10% annual flight-distance budget. As a retrospective diagnostic, we fixed our predictions and matched Google's flagged share of flight distance to ours within each season. Aggregated by observed positive area, Google then captured 64.15%. The gap narrowed from 5.56 to 3.98 percentage points.

| Season | Share of flight distance flagged by each model | Clean Skies area capture | Google area capture |
| --- | ---: | ---: | ---: |
| Winter | 22.95% | 81.42% | 85.76% |
| Spring | 8.06% | 54.81% | 60.08% |
| Summer | 1.64% | 25.81% | 25.94% |
| Fall | 6.62% | 48.81% | 52.43% |

This diagnostic shows how the allocation across seasons affects the comparison. The remaining difference includes ranking cells and days within seasons, weather-source differences, possible timing differences, and other model differences. It does not establish how much each contributes. Google’s original issue times are unverified for these benchmark forecasts.

[Reproduce the seasonal comparison](google_seasons.py)
