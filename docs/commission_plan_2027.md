# 2027 commission plan: account executives

Tidewell (made-up company and data) | Prepared for the Director of Sales, FP&A and HR

## The short version

- **On-target pay of $200K, split 50/50:** $100K base salary and $100K in commission at the full-year quota of $1.02M. That is 9.82% of every dollar of new ARR up to quota
- **Higher rates above quota, with no cap:** 1.5 times the rate from 100% to 150% of quota, 2 times above that
- **Measure the higher rates on the year to date, never quarter by quarter.** Quarterly measurement would add $67K a year against $28K, because 89% of reps who finish the year at or under quota would still collect them for one strong quarter
- **Total sales pay comes to about 20.1% of the new ARR it brings in**, against 19.8% for a flat rate
- **Expect fewer than half of reps to reach quota (45%)**. A quota of $956K would put 60% there, but the plan needs $1.02M unless the hiring plan grows

## Rates

| Year-to-date new ARR | In dollars | Commission on each dollar in this band |
|---|---|---|
| Up to 100% of quota | $0 to $1.02M | 9.82% |
| 100% to 150% | $1.02M to $1.53M | 14.73% |
| Above 150% | above $1.53M | 19.64% |

## What a rep earns

| Share of quota | New ARR | Total pay, flat rate | Total pay, this plan |
|---|---|---|---|
| 50% | $509K | $150K | $150K |
| 80% | $814K | $180K | $180K |
| 100% | $1.02M | $200K | $200K |
| 120% | $1.22M | $220K | $230K |
| 150% | $1.53M | $250K | $275K |
| 200% | $2.04M | $300K | $375K |

## Cost for 10 ramped reps, by design

| Design | Commission a year | Pay as a share of new ARR | Rate paid on sales above quota |
|---|---|---|---|
| One flat rate | $983K | 19.8% | 9.8% |
| Higher rates, measured on the year (this plan) | $1.01M | 20.1% | 14.7% |
| Higher rates, measured each quarter | $1.05M | 20.5% | 18.3% |

## Rules

1. **When it's earned:** on the signed contract, on first-year new ARR only. A multi-year deal counts its first year
2. **When it's paid:** each quarter, on year-to-date new ARR. Higher rates start once the year-to-date total passes the annual quota, so one big quarter doesn't pay them early
3. **Clawback:** if a customer cancels or doesn't pay within 90 days, the commission comes back off the next payment
4. **Partner deals:** paid at the same rates, but only once the deal is marked partner-sourced and names the partner. Today 71 deals name a partner without the mark, so this rule fixes the reporting gap without extra admin
5. **New hires:** same rates, with a quota that builds over the first four months as they ramp
6. **Leavers:** paid on deals signed before their last day, subject to the clawback rule

## How it was worked out

- 20,000 rep years, each built from four quarters drawn from what fully ramped reps actually won over the last two years
- On-target pay of $200K and the 50/50 split are assumptions for a mid-market software sales role; change them in `src/commission_plan.py` and re-run

## Before launch

1. **Finance signs off the cost** alongside the hiring plan
2. **HR reviews the plan document** and every rep signs it before 1 January
3. **Test the payout math on 2026 deals** in the commission tool before the first payment, and fix any deal the tool credits differently from the CRM
4. **Check at mid-year:** if fewer than 40% of reps are on pace, revisit the quotas, not the rates
