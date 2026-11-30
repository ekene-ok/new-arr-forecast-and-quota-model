"""Can the sales team carry next year's new ARR plan, and what quota is fair per rep?

Capacity comes from what fully ramped reps actually won per quarter in the last two years, not from the plan.
The simulation draws each rep's quarters from that record, lets reps leave at the historical rate (replaced two months
later by a new hire who needs four months to ramp), and repeats 10,000 times. It then adds new hires at the start
of the year, one at a time, to see how many the plan needs.
"""
import numpy as np
import pandas as pd

PLAN_2027 = 10_800_000          # the plan: about 25% more new ARR than 2026
QUARTERLY_LEAVE_RATE = 0.04     # about 15% of reps leave in a year
BACKFILL_MONTHS = 2
RAMP_MONTHS = 4
SIMULATIONS = 10_000
SEED = 11
OVER_ASSIGNMENT = 1.10          # quotas add up to 10% more than the plan, so the plan survives some misses


def months_between(start, end):
    return (end.year - start.year) * 12 + end.month - start.month + (end.day - start.day) / 30


def ramped_quarters(opps, reps):
    """New ARR won by each rep in each closed quarter in which they were fully ramped for the whole quarter."""
    won = opps[opps.outcome == "Won"].groupby(["quarter", "rep"]).amount.sum()
    rows = []
    for q in sorted(opps.quarter.unique())[:-1]:
        start, end = pd.Period(q).start_time, pd.Period(q).end_time
        for r in reps.itertuples():
            hired, left = pd.Timestamp(r.hired), pd.Timestamp(r.left) if isinstance(r.left, str) else None
            if months_between(hired, start) >= RAMP_MONTHS and (left is None or left >= end):
                rows.append({"quarter": q, "rep": r.rep, "won": won.get((q, r.rep), 0.0)})
    return pd.DataFrame(rows)


def simulate(record, starting_reps, hires, rng):
    """Total new ARR for the year in each simulation. starting_reps are ramped on 1 January; hires start then."""
    draws = record.won.to_numpy()
    hired = np.tile(np.array([-RAMP_MONTHS] * starting_reps + [0] * hires, dtype=float), (SIMULATIONS, 1))
    total = np.zeros(SIMULATIONS)
    for q in range(4):
        share = np.mean([np.clip((q * 3 + m - hired) / RAMP_MONTHS, 0, 1) for m in range(3)], axis=0)
        total += (draws[rng.integers(len(draws), size=hired.shape)] * share).sum(axis=1)
        leave = rng.random(hired.shape) < QUARTERLY_LEAVE_RATE
        hired[leave] = (q + 1) * 3 + BACKFILL_MONTHS            # the replacement starts two months later
    return total


def main(opps, reps):
    record = ramped_quarters(opps, reps)
    rng = np.random.default_rng(SEED)
    current = reps[reps.left.isna()]
    starting = len(current)
    rows = []
    for hires in range(0, 5):
        t = simulate(record, starting, hires, rng)
        rows.append({"new_hires_in_january": hires, "reps": starting + hires,
                     "capacity_p10": round(np.percentile(t, 10), -3), "capacity_p50": round(np.percentile(t, 50), -3),
                     "capacity_p90": round(np.percentile(t, 90), -3),
                     "chance_of_plan": round(float((t >= PLAN_2027).mean()), 3)})
    cap = pd.DataFrame(rows)
    per_q = record.won.median()
    needed = cap[cap.capacity_p50 >= PLAN_2027].new_hires_in_january
    hires_needed = int(needed.iloc[0]) if len(needed) else None
    # Full-year quota for a ramped rep if the plan is split across the team with the hires that make it reachable;
    # a January hire carries a lower first-year quota while they ramp
    hires = hires_needed or 0
    ramp_year_share = np.mean([np.clip((m + 0.5) / RAMP_MONTHS, 0, 1) for m in range(12)])
    seats = starting + hires * ramp_year_share
    quota = PLAN_2027 * OVER_ASSIGNMENT / seats
    summary = pd.Series({
        "plan_2027": PLAN_2027, "reps_today": starting,
        "ramped_rep_quarters_in_record": len(record),
        "median_won_per_ramped_rep_quarter": round(per_q, -2),
        "median_won_per_ramped_rep_year": round(per_q * 4, -3),
        "capacity_p50_no_hires": cap.capacity_p50.iloc[0],
        "chance_of_plan_no_hires": cap.chance_of_plan.iloc[0],
        "gap_p50_no_hires": round(PLAN_2027 - cap.capacity_p50.iloc[0], -3),
        "hires_needed_for_even_odds": hires_needed,
        "full_year_quota_per_ramped_rep": round(quota, -3),
        "quota_vs_median_rep_year": round(quota / (per_q * 4), 2),
    })
    return record, cap, summary
