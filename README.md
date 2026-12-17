# Will the sales team hit this quarter's new ARR target?

**In one line:** probably not. A forecast based on how deals really close lands $224K short of the $2.4M target, while the CRM's built-in number says $3.15M.

Sales leaders have to promise a number weeks before a quarter ends. This project follows Tidewell, a made-up software company with 10 salespeople and nine quarters of made-up deals. I asked which forecast lands closest, where this quarter will end, and whether the team can carry next year's plan.

## What I found

- **The built-in forecast is far too high:** it assumes a deal at Contract sent closes 90% of the time, but only 55% did. It ran high every quarter, by 40% on average
- **A forecast based on real results missed by 6% on average,** against 8% for salespeople's own calls, which usually came in low
- **This quarter will likely end near $2.18M,** with about an 8% chance of reaching $2.4M. Five promised deals worth $165K have gone quiet for three weeks
- **Next year's plan needs two more salespeople:** without them, the chance of making the $10.8M plan is 2%. With two January hires, it is 70%

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="charts/01_this_quarter_call_dark.png">
  <img alt="This quarter will likely land $224K short of the $2.40M target" src="charts/01_this_quarter_call.png">
</picture>

**How to read it:** each bar is a forecast made with four weeks to go. The dotted line is the target. Only the red bar uses how similar deals actually closed.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="charts/02_forecast_accuracy_dark.png">
  <img alt="Adjusting for deals that slip cut the average forecast miss to 6%" src="charts/02_forecast_accuracy.png">
</picture>

**How to read it:** each bar is how far that forecast was from the final result, on average, over six past quarters. Shorter is better.

## What I'd do

1. **Promise $2.18M, not $3.15M,** and use real closing rates from the last four quarters in place of the built-in ones
2. **Check every promised deal each week.** No activity for three weeks, or a close date moved twice, means review it or take it off the list. See the [weekly brief](docs/weekly_business_review.md)
3. **Hire two salespeople in January** and set full-year quotas near $1.02M, close to what a typical salesperson really sells. See the [2027 quota plan](docs/quota_plan_2027.md)
4. **Pay higher commission rates only once a salesperson passes the full-year quota.** Checking each quarter instead would cost 2.4 times as much, mostly paid to people who end the year under quota. See the [2027 commission plan](docs/commission_plan_2027.md)

## Words used here

- **New ARR:** the yearly value of contracts signed by new customers
- **Forecast:** the number Sales leadership promises for the quarter
- **Promised deal (Commit):** a deal a salesperson says will close this quarter
- **Slip:** when a deal expected this quarter moves to a later one
- **Quota:** how much new ARR each salesperson is expected to sell
- **Commission:** the share of each sale a salesperson is paid on top of their salary

<details>
<summary><b>The full analysis: method, detail and how to run it</b> (for technical readers)</summary>

### Data

`src/generate_data.py` (seed 2027) writes 1,718 synthetic HubSpot-style deals for Tidewell from Q4 2024 to Q4 2026, as each quarter looked in week 9 of 13, with the final outcome for closed quarters. Each deal has a rep, segment (SMB or mid-market), amount, stage, forecast category, days since last activity, number of close-date pushes, source and partner. Deals already won by week 9 and deals created after week 9 that closed in the quarter are included. The planted effects:

- True in-quarter win rates well below HubSpot's default stage probabilities, because many late-stage deals slip
- Deals with no activity for 21+ days win at about a third of the normal rate; deals pushed twice or more at about half
- Two reps over-commit and one holds back
- SMB win rates fall by about a quarter after a price increase in April 2026
- A quarter of partner-sourced deals name a partner but have a blank source

Rep targets are $240K a quarter for a ramped rep, prorated while a new rep ramps over four months.

### The three forecasts

| Method | How it works |
|---|---|
| Stage-weighted | Won by week 9, plus each open deal's amount times HubSpot's default stage probability (20% to 90%) |
| Rep commit | Won by week 9, plus every deal reps marked as Commit |
| Adjusted | Won by week 9, plus each open deal's amount times the in-quarter win rate of clean deals at that stage over the previous four quarters, cut by the observed effect of 21+ days without activity (to 23% of the stage rate) or two or more pushes (54%), plus the average value of deals created after week 9 |

The adjusted method is tested out of sample: each quarter is forecast using only quarters that had already ended (at least two, at most four). The likely range for the current quarter comes from 10,000 simulations in which each open deal closes at its adjusted probability and late deals bring in what they did in one of the last four quarters.

### Backtest, six quarters

| Quarter | Actual | Stage-weighted | Rep commit | Adjusted |
|---|---|---|---|---|
| Q2 2025 | $2.62M | $4.02M (+54%) | $2.60M (-1%) | $2.78M (+6%) |
| Q3 2025 | $2.25M | $2.92M (+29%) | $1.89M (-16%) | $2.03M (-10%) |
| Q4 2025 | $2.11M | $2.67M (+27%) | $1.80M (-14%) | $1.97M (-6%) |
| Q1 2026 | $1.93M | $2.78M (+44%) | $1.99M (+3%) | $1.95M (+1%) |
| Q2 2026 | $2.02M | $2.87M (+42%) | $2.12M (+5%) | $2.26M (+12%) |
| Q3 2026 | $2.47M | $3.50M (+41%) | $2.25M (-9%) | $2.46M (0%) |
| **Average miss** | | **40%** | **8%** | **6%** |

The adjusted forecast's worst quarter, Q2 2026, is the first after the price increase: it learned from quarters when small-company deals still closed more often. That is why conversion drift is one of the weekly warning signs.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="charts/03_stage_probability_vs_actual_dark.png">
  <img alt="Deals at Contract sent closed in the quarter 55% of the time, not 90%" src="charts/03_stage_probability_vs_actual.png">
</picture>

Across all stages, about a quarter to a half of open deals slipped to a later quarter rather than being lost ([results/win_rate_by_stage.csv](results/win_rate_by_stage.csv)).

### Early-warning signs

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="charts/04_commit_warning_signs_dark.png">
  <img alt="Commit deals with no activity for 3+ weeks closed only 9% of the time" src="charts/04_commit_warning_signs.png">
</picture>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="charts/05_price_change_dark.png">
  <img alt="Small-company deals close less often since the April price increase" src="charts/05_price_change.png">
</picture>

Mid-market late-stage deals did not fall after the price increase; the rise to 61% rests on 51 deals and is likely noise.

Other signals ([results/](results/)):

- **Coverage:** Priya (0.9x), Omar (1.4x) and Theo (1.6x) have less than twice their remaining Q4 target in open pipeline
- **Commit accuracy:** over past quarters, Theo's Commit closed 44% by value, against 58% for Maya; 60% of Priya's won value came from deals she had left in Best case
- **Hygiene:** 71 deals name a partner but are not marked partner-sourced, so partner revenue is under-reported
- **What moved this week:** 13 deals moved up a stage ($313K), 8 were pushed to Q1 ($200K) and 6 joined the quarter ($107K); the adjusted forecast rose $26K

### Current quarter by rep

| Rep | Q4 target | Won by week 9 | Open pipeline | Coverage of remaining target |
|---|---|---|---|---|
| Priya | $240K | $50K | $163K | 0.9x |
| Omar | $240K | $29K | $291K | 1.4x |
| Theo | $240K | $72K | $266K | 1.6x |
| Maya | $240K | $112K | $292K | 2.3x |
| Grace | $240K | $93K | $342K | 2.3x |
| Nadia | $240K | $108K | $337K | 2.6x |
| Lena | $240K | $146K | $247K | 2.6x |
| Sam | $240K | $124K | $322K | 2.8x |
| Ivan | $240K | $166K | $412K | 5.6x |
| Kofi | $240K | $140K | $595K | 6.0x |

### 2027 capacity and quotas

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="charts/06_capacity_2027_dark.png">
  <img alt="The team needs 2 more reps in January to make 2027's plan more likely than not" src="charts/06_capacity_2027.png">
</picture>

`src/quota_capacity.py` builds capacity from the 66 quarters in which a rep was fully ramped for the whole quarter (median $249K a quarter, about $995K a year). Each of 10,000 simulated years draws every rep's quarters from that record, applies a 4% chance a quarter that a rep leaves (backfilled two months later, then four months to ramp) and ramps January hires from zero. The plan is $10.8M, about 25% above 2026. Quotas are set to add up to 110% of plan; with two January hires carrying a ramp-year quota, a ramped rep's full-year quota comes to about $1.02M, 1.02 times the median rep year.

### 2027 commission plan

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="charts/07_commission_accelerators_dark.png">
  <img alt="Quarterly accelerators would cost 2.4 times as much as annual ones" src="charts/07_commission_accelerators.png">
</picture>

`src/commission_plan.py` turns the $1.02M quota into an account executive plan: $200K on-target earnings, 50/50 base and commission, so 9.82% of new ARR up to quota, 1.5 times that from 100% to 150% and 2 times above, uncapped. It simulates 20,000 rep years, each made of four quarters drawn from the 66 ramped rep quarters, and compares three designs that all pay the same at 100%:

| Design | Commission a year, 10 ramped reps | Pay as a share of new ARR | Rate on sales above quota |
|---|---|---|---|
| One flat rate | $983K | 19.8% | 9.8% |
| Accelerators measured on the year | $1.01M | 20.1% | 14.7% |
| Accelerators measured each quarter | $1.05M | 20.5% | 18.3% |

Quarterly measurement costs $67K a year over flat against $28K for annual, and 89% of rep years that end at or under quota still earn some accelerator pay, which also rewards moving deals between quarters. Only 45% of rep years reach the $1.02M quota; $956K would put 60% there, so the quota is tight and attrition is worth watching. The [plan document](docs/commission_plan_2027.md) sets out the rates, pay at each level of attainment, crediting, clawback, partner and new-hire rules, and launch steps. On-target earnings and the split are assumptions; change them at the top of the script.

### What would change the answer

- If the price increase keeps pulling SMB win rates down, the adjusted forecast is still slightly high for SMB deals, and next year's capacity is lower
- Four quarters is a short window; a real version would test longer windows and segment-level rates once there is enough history
- The capacity model treats each rep-quarter as independent; real reps have streaks, and territory changes can move results

### How to run it

```bash
pip install -r requirements.txt
python src/generate_data.py        # data/
python src/run_analysis.py         # results/
python src/make_charts.py          # charts/
CHART_THEME=dark python src/make_charts.py   # dark-mode charts
python src/make_docs.py            # the weekly brief, 2027 quota plan and 2027 commission plan in docs/
python -m pytest tests
```

### What's in the repo

| Path | What it holds |
|---|---|
| `src/generate_data.py` | The synthetic deals, reps and targets |
| `sql/` | Eight DuckDB queries: quarter results, stage win rates, warning signs, commit accuracy by rep, price-change drift, current quarter by rep, what moved, hygiene |
| `src/forecast.py` | The three forecasts, the backtest and the current-quarter range |
| `src/quota_capacity.py` | The 2027 capacity simulation and quota |
| `src/commission_plan.py` | The 2027 commission plan and what each design costs |
| `src/make_charts.py`, `src/brand_style.py` | Charts, light and dark |
| `src/make_docs.py`, `docs/` | The weekly business review brief, the 2027 quota plan and the 2027 commission plan |
| `results/` | Every number in this README |
| `tests/` | Checks that the pipeline reproduces the headline numbers |

### Limits

- All data is made up; Tidewell is fictional
- Effects are planted at known rates, so the methods are shown working, not proven on a real company
- The weekly review compares this week with last week only; a live version would keep every week's snapshot

### Tools

SQL (DuckDB), Python (pandas, numpy, matplotlib), pytest.

</details>

MIT licence. Made by [Ekene Okafor](https://linkedin.com/in/cnokafor).
