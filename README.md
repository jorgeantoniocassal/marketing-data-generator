# marketing-data-generator

I made this for the Improvado dashboard challenge. The task was to recreate their cross-channel dashboard in a BI tool of your choice, but no dataset came with it. So I wrote a script that fakes a year of daily ad data for a made-up B2B SaaS company. Then I built the dashboard in Power BI on top of it.

I didn't want the numbers to be pure random noise, because then the dashboard has nothing to say. So I hid a few things in the data on purpose:

- StackAdapt gets about 60% more budget in the second half of the year, but the leads get worse. CPA goes up even though they're spending more.
- In August there's a budget test on Google non-brand search. It scales nicely, so search is basically leaving money on the table.
- The Facebook prospecting video runs all year with the same creative. CTR slowly dies (creative fatigue, classic).
- Organic grows all year at zero cost, so SEO is pulling its weight.
- Bing's conversion tag "breaks" Sep 8–14. There are clicks but zero conversions. If you're looking at the dashboard and think Bing just stopped converting that week... nope, it's a tracking issue haha.

The idea is that you can open the dashboard and land on a real recommendation: move budget out of prospecting programmatic and into search and LinkedIn, refresh the FB creative, and get someone to fix the Bing tag.

## Running it

```
pip install -r requirements.txt
python generate_marketing_data.py --summary
```

That writes `data/marketing_data.csv`, about 6.5k rows: 18 ad sets × 365 days. `--summary` prints CTR / CPA / ROAS by channel and source, so you can check the stories actually show up. You can also pass `--seed`, `--start`, `--end` and `--output`. The seed is fixed at 42, so you get the same data every time unless you change it.

Columns: Date, Channel, Data Source, Campaign, Ad Set, Spend, Impressions, Clicks, Video Views, Conversions (demo requests) and Conversion Value (pipeline $, used for ROAS).

## How the numbers are made

Each ad set starts from a baseline CPM, CTR, conversion rate and $ per conversion. I kept those close to normal B2B ranges, like search CPCs of roughly $3–15 and display CTR around 0.1%. On top of that:

- weekends are ~28% lower, because nobody's booking B2B demos on a Saturday
- a soft yearly seasonality (±12%), plus a +25% Q4 push
- some log-normal noise on spend, CTR and value
- clicks, conversions and video views drawn from a Poisson, so they're whole numbers and jump around like real daily data

The stories themselves are all in `apply_scenarios()` if you want to tweak them.

Just numpy + pandas, nothing fancy.
