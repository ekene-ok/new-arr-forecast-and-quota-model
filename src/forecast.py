"""Three ways to forecast the quarter from week 9, tested on six past quarters, then used on the current one.

1. Stage-weighted: HubSpot's default probability for each stage, times the deal amount
2. Rep commit: everything the reps marked as Commit
3. Adjusted: each open deal gets the rate at which similar deals actually closed in the last four quarters
   (by stage, lowered when the deal has had no activity for three weeks or its close date has moved twice),
   plus the typical value of deals created and won after week 9

Every method adds the new ARR already won by week 9. The adjusted method only ever learns from quarters
that had ended before the one it forecasts.
"""
import numpy as np
import pandas as pd

STAGES = ["Appointment scheduled", "Qualified to buy", "Presentation scheduled",
          "Decision maker bought-in", "Contract sent"]
HUBSPOT_PROB = dict(zip(STAGES, [0.20, 0.40, 0.60, 0.80, 0.90]))
WINDOW = 4          # quarters of history the adjusted method learns from
MIN_HISTORY = 2
SIMULATIONS = 10_000
SEED = 7


def open_deals(g):
    return g[g.stage.isin(STAGES) & (g.outcome != "Pushed out this week")]


def flags(d):
    return (d.days_since_activity >= 21), (d.close_date_pushes >= 2)


def learn(history):
    """Win-this-quarter rates from closed quarters: a rate per stage for clean deals, and how much each warning sign
    cuts it (actual wins against what the stage rate predicts)."""
    o = open_deals(history)
    won = (o.outcome == "Won").astype(float)
    stalled, pushed = flags(o)
    clean = ~stalled & ~pushed
    rate = won[clean].groupby(o.stage[clean]).mean().reindex(STAGES).fillna(0.0)
    expected = o.stage.map(rate)
    cut = {}
    for name, mask in (("stalled", stalled), ("pushed", pushed)):
        cut[name] = won[mask].sum() / max(expected[mask].sum(), 1e-9)
    late = history[history.stage == "Created after week 9"].groupby("quarter").amount.sum()
    late = late.reindex(history.quarter.unique()).fillna(0)
    return rate, cut, late


def adjusted_probability(deals, rate, cut):
    stalled, pushed = flags(deals)
    p = deals.stage.map(rate).astype(float)
    p = p * np.where(stalled, cut["stalled"], 1.0) * np.where(pushed, cut["pushed"], 1.0)
    return p.clip(0, 1)


def forecast_quarter(g, history):
    won_so_far = g.loc[g.stage == "Closed won", "amount"].sum()
    o = open_deals(g)
    out = {"won_by_week_9": won_so_far,
           "stage_weighted": won_so_far + (o.amount * o.stage.map(HUBSPOT_PROB)).sum(),
           "rep_commit": won_so_far + o.loc[o.forecast_category == "Commit", "amount"].sum()}
    rate, cut, late = learn(history)
    p = adjusted_probability(o, rate, cut)
    out["adjusted"] = won_so_far + (o.amount * p).sum() + late.mean()
    return out, o.assign(adjusted_probability=p), late, cut


def main(opps, targets):
    quarters = sorted(opps.quarter.unique())
    current = quarters[-1]
    target = targets.groupby("quarter").target.sum()
    actual = opps[opps.outcome == "Won"].groupby("quarter").amount.sum()

    rows = []
    for i, q in enumerate(quarters[:-1]):
        if i < MIN_HISTORY:
            continue
        hist = opps[opps.quarter.isin(quarters[max(0, i - WINDOW):i])]
        f, *_ = forecast_quarter(opps[opps.quarter == q], hist)
        rows.append({"quarter": q, "target": target[q], "actual": actual[q], **f})
    bt = pd.DataFrame(rows)
    for m in ("stage_weighted", "rep_commit", "adjusted"):
        bt[f"{m}_error"] = ((bt[m] - bt.actual) / bt.actual).round(3)

    summary = pd.DataFrame([
        {"method": m,
         "average_miss": round(bt[f"{m}_error"].abs().mean(), 3),
         "largest_miss": round(bt[f"{m}_error"].abs().max(), 3),
         "average_bias": round(bt[f"{m}_error"].mean(), 3),
         "quarters_within_10_percent": int((bt[f"{m}_error"].abs() <= 0.10).sum())}
        for m in ("stage_weighted", "rep_commit", "adjusted")])

    # The current quarter
    i = len(quarters) - 1
    hist = opps[opps.quarter.isin(quarters[i - WINDOW:i])]
    g = opps[opps.quarter == current]
    f, deals, late, cut = forecast_quarter(g, hist)

    # A range for the adjusted forecast: each open deal closes or not at its probability,
    # and late deals bring in what they did in one of the last four quarters
    rng = np.random.default_rng(SEED)
    sims = f["won_by_week_9"] + (rng.random((SIMULATIONS, len(deals))) < deals.adjusted_probability.to_numpy()) \
        @ deals.amount.to_numpy() + rng.choice(late.to_numpy(), SIMULATIONS)

    # Last week's forecast, for "what moved": pushed-out deals were still in, new deals were not,
    # and deals that moved up a stage were one stage lower
    lw = g[g.in_quarter_last_week.astype(str).str.lower() == "true"].copy()
    lw["stage"] = lw.stage_last_week
    lw["outcome"] = "Open"
    lw.loc[lw.stage == "Closed won", "outcome"] = "Won"
    f_last, *_ = forecast_quarter(lw, hist)

    current_row = {"quarter": current, "target": target[current], **{k: round(v) for k, v in f.items()},
                   "adjusted_last_week": round(f_last["adjusted"]),
                   "adjusted_p10": round(np.percentile(sims, 10)), "adjusted_p90": round(np.percentile(sims, 90)),
                   "chance_of_hitting_target": round(float((sims >= target[current]).mean()), 3),
                   "late_deal_value_expected": round(late.mean()),
                   "stalled_cut": round(cut["stalled"], 2), "pushed_cut": round(cut["pushed"], 2)}

    stalled, pushed = flags(deals)
    deals = deals.assign(stalled=stalled, pushed_twice=pushed,
                         expected_value=(deals.amount * deals.adjusted_probability).round(0),
                         hubspot_expected=(deals.amount * deals.stage.map(HUBSPOT_PROB)).round(0),
                         gap_to_hubspot=(deals.amount * (deals.stage.map(HUBSPOT_PROB) - deals.adjusted_probability)).round(0))
    cols = ["deal_id", "rep", "segment", "amount", "stage", "forecast_category", "days_since_activity",
            "close_date_pushes", "stalled", "pushed_twice", "adjusted_probability", "expected_value",
            "hubspot_expected", "gap_to_hubspot"]
    deals = deals[cols].sort_values("gap_to_hubspot", ascending=False)
    deals["adjusted_probability"] = deals.adjusted_probability.round(3)
    money = ["target", "actual", "won_by_week_9", "stage_weighted", "rep_commit", "adjusted"]
    bt[money] = bt[money].round(0)
    return bt, summary, pd.Series(current_row), deals
