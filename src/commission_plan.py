"""What should a 2027 account executive commission plan pay, and what will it cost?

Builds on the quota from quota_capacity.py. Each simulated rep year draws four quarters from what fully ramped reps
actually won, so the spread of results is the team's real spread, not a guess. Three designs are compared:

- flat: the same commission rate on every dollar
- accelerated (annual): the base rate up to quota, 1.5 times the rate from 100% to 150% of quota, 2 times above that,
  measured on the full year
- accelerated (quarterly): the same rates, measured each quarter against a quarter of the annual quota

All three pay exactly the same at 100% of quota, so the comparison shows what the shape of the plan costs.
"""
import numpy as np
import pandas as pd

OTE = 200_000                   # on-target earnings for a ramped rep: base plus commission at 100% of quota
BASE_SHARE = 0.50               # 50/50 split between base salary and target commission
TIERS = [(1.0, 1.0), (1.5, 1.5), (np.inf, 2.0)]   # (attainment up to, multiplier on the base rate)
REP_YEARS = 20_000
TEAM = 10                       # ramped reps on the team today
SEED = 23


def tiered(attainment):
    """Commission as a share of target commission, for an array of attainment (1.0 = 100% of quota)."""
    a = np.asarray(attainment, dtype=float)
    paid, floor = np.zeros_like(a), 0.0
    for top, mult in TIERS:
        paid += np.clip(a - floor, 0, top - floor) * mult
        floor = top
    return paid


def rep_years(record, rng):
    """New ARR won in each of four quarters for REP_YEARS simulated ramped rep years."""
    draws = record.won.to_numpy()
    return draws[rng.integers(len(draws), size=(REP_YEARS, 4))]


def main(record, quota):
    rng = np.random.default_rng(SEED)
    q = rep_years(record, rng)
    won = q.sum(axis=1)
    attain = won / quota
    target_commission = OTE * (1 - BASE_SHARE)
    base = OTE * BASE_SHARE
    rate = target_commission / quota

    designs = {
        "flat": target_commission * attain,
        "accelerated_annual": target_commission * tiered(attain),
        "accelerated_quarterly": (target_commission / 4 * tiered(q / (quota / 4))).sum(axis=1),
    }
    rows = []
    for name, paid in designs.items():
        rows.append({
            "design": name,
            "commission_per_rep_median": round(np.median(paid), -2),
            "commission_per_rep_average": round(paid.mean(), -2),
            "team_commission_average": round(paid.mean() * TEAM, -3),
            "pay_top_tenth_average": round((base + paid[attain >= np.percentile(attain, 90)]).mean(), -2),
            "cost_of_sales": round((base + paid).sum() / won.sum(), 4),
            "commission_per_dollar_above_quota": round(
                (paid[attain > 1] - target_commission).sum() / (won[attain > 1] - quota).sum(), 4),
        })
    cost = pd.DataFrame(rows)

    # What a rep takes home at set levels of attainment, for the plan sheet
    levels = np.array([0.5, 0.8, 1.0, 1.2, 1.5, 2.0])
    pay = pd.DataFrame({
        "attainment": levels,
        "new_arr": (levels * quota).round(-3),
        "flat_total_pay": (base + target_commission * levels).round(-2),
        "accelerated_total_pay": (base + target_commission * tiered(levels)).round(-2),
    })

    # The same full year paid two ways: the extra cost of measuring accelerators quarterly comes from good quarters
    # inside ordinary years, so look at reps who ended the year at or below quota
    at_or_below = attain <= 1
    extra = designs["accelerated_quarterly"] - designs["accelerated_annual"]
    annual = designs["accelerated_annual"].mean() * TEAM
    quarterly = designs["accelerated_quarterly"].mean() * TEAM
    summary = pd.Series({
        "quota": quota,
        "ote": OTE,
        "base_salary": base,
        "target_commission": target_commission,
        "base_rate": round(rate, 4),
        "rep_years_simulated": REP_YEARS,
        "share_reps_at_or_above_quota": round(float((attain >= 1).mean()), 3),
        "share_reps_below_half_quota": round(float((attain < 0.5).mean()), 3),
        "share_reps_above_150": round(float((attain > 1.5).mean()), 3),
        "cost_of_sales_accelerated_annual": cost.set_index("design").loc["accelerated_annual", "cost_of_sales"],
        "team_commission_annual": round(annual, -3),
        "team_commission_quarterly": round(quarterly, -3),
        "extra_quarterly_vs_annual_team": round(quarterly - annual, -3),
        "share_at_or_below_quota_paid_accelerators_quarterly": round(float((extra[at_or_below] > 0).mean()), 3),
        "extra_for_at_or_below_quota_rep_average": round(float(extra[at_or_below].mean()), -2),
        "extra_annual_vs_flat_team": round(annual - designs["flat"].mean() * TEAM, -3),
        "extra_quarterly_vs_flat_team": round(quarterly - designs["flat"].mean() * TEAM, -3),
        "quota_for_60_percent_at_quota": round(float(np.percentile(won, 40)), -3),
    })
    return cost, pay, summary
