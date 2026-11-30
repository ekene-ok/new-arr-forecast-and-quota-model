"""Made-up new business pipeline for Tidewell, a fictional software company.

Tidewell sells a document workflow tool to small and mid-sized companies. Ten account executives
work new business deals in a HubSpot-style pipeline. Each quarter is captured as it looked in week 9
of 13 (the point where Sales leadership has to commit to a number), then followed to the end of the quarter.

The problems to be found are planted at known rates:
- HubSpot's default stage probabilities are too generous: many deals that look late-stage slip out of the quarter
- deals with no activity for three weeks or more, or whose close date has already moved twice, close far less often
- two reps put too much in Commit and one rep holds back
- a price increase from April 2026 lowers how often small-company deals close
- some partner-sourced deals name a partner but are not marked as partner-sourced

Writes data/opportunities.csv, data/reps.csv and data/targets.csv (each rep's quarterly target). Run: python src/generate_data.py
"""
from pathlib import Path
import numpy as np
import pandas as pd

SEED = 2027
ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"

QUARTERS = pd.period_range("2024Q4", "2026Q4", freq="Q")       # last one is the current quarter
CURRENT = QUARTERS[-1]
SNAPSHOT_DAY = 60                                                # 30 Nov 2026 is day 60 of the quarter, week 9
PRICE_CHANGE = pd.Period("2026Q2", freq="Q")

# HubSpot's default deal stages and the probability HubSpot gives each one
STAGES = ["Appointment scheduled", "Qualified to buy", "Presentation scheduled",
          "Decision maker bought-in", "Contract sent"]
HUBSPOT_PROB = [0.20, 0.40, 0.60, 0.80, 0.90]
TRUE_WIN = [0.05, 0.13, 0.28, 0.47, 0.64]                        # real chance of closing this quarter
STAGE_MIX = [0.10, 0.17, 0.25, 0.25, 0.23]                       # open deals closing this quarter, at week 9

# rep: hire date, skill (1 = average), how freely they mark deals as Commit (1 = average)
REPS = {
    "Maya":  ("2022-03-01", 1.10, 1.0),
    "Theo":  ("2021-09-01", 1.00, 1.6),
    "Priya": ("2023-01-15", 1.15, 0.5),
    "Sam":   ("2022-08-01", 0.95, 1.0),
    "Lena":  ("2023-06-01", 1.00, 1.0),
    "Omar":  ("2024-02-01", 0.90, 1.7),
    "Grace": ("2021-05-01", 1.05, 1.0),
    "Kofi":  ("2024-09-01", 1.00, 1.0),
    "Nadia": ("2026-04-01", 1.00, 1.0),
    "Ivan":  ("2026-06-01", 0.95, 1.0),
}
LEFT = {"Ben": ("2021-11-01", "2025-07-31", 0.95, 1.0)}          # a rep who left in 2025
QUOTA_PER_RAMPED_REP = 240_000                                   # new ARR per quarter
PARTNERS = ["Northbeam Consulting", "Clearpath IT", "Harbor Systems"]


def ramp(months):
    """Share of full productivity by months since hire: four months to ramp."""
    return float(np.clip(months / 4, 0, 1))


def months_between(start, end):
    return (end.year - start.year) * 12 + end.month - start.month + (end.day - start.day) / 30


def roster():
    rows = [(r, pd.Timestamp(h), pd.NaT, s, c) for r, (h, s, c) in REPS.items()]
    rows += [(r, pd.Timestamp(h), pd.Timestamp(e), s, c) for r, (h, e, s, c) in LEFT.items()]
    return pd.DataFrame(rows, columns=["rep", "hired", "left", "skill", "commit_habit"])


def make_deal(rng, q, rep, skill, habit, ramp_share, ids, kind):
    """One deal expected to close in quarter q, as seen in week 9."""
    seg = "SMB" if rng.random() < 0.6 else "Mid-market"
    base = 12_500 if seg == "SMB" else 36_000
    if seg == "SMB" and q >= PRICE_CHANGE:
        base *= 1.12
    amount = float(np.round(rng.lognormal(np.log(base), 0.45), -2))
    src = rng.choice(["Rep", "Inbound", "Partner"], p=[0.55, 0.30, 0.15])
    partner = rng.choice(PARTNERS) if src == "Partner" else ""
    recorded = src if not (src == "Partner" and rng.random() < 0.25) else ""

    start = q.start_time
    snap = start + pd.Timedelta(days=SNAPSHOT_DAY)
    created = snap - pd.Timedelta(days=int(rng.integers(20, 160)))
    row = dict(deal_id=f"D{next(ids):05d}", quarter=str(q), rep=rep, segment=seg, amount=amount,
               source=recorded, partner_name=partner, created=created.date())

    if kind == "won_before":                                     # closed won before week 9
        row.update(stage="Closed won", forecast_category="Closed", days_since_activity=0,
                   close_date_pushes=int(rng.poisson(0.4)), outcome="Won",
                   close_date=(start + pd.Timedelta(days=int(rng.integers(3, SNAPSHOT_DAY)))).date())
        return row
    if kind == "late":                                           # created after week 9 and won in the quarter
        row.update(stage="Created after week 9", forecast_category="Not in pipeline", days_since_activity=0,
                   close_date_pushes=0, outcome="Won", amount=float(np.round(amount * 0.7, -2)),
                   created=(snap + pd.Timedelta(days=int(rng.integers(1, 20)))).date(),
                   close_date=(snap + pd.Timedelta(days=int(rng.integers(20, 31)))).date())
        return row

    s = int(rng.choice(5, p=STAGE_MIX))
    stalled_days = int(np.clip(rng.lognormal(np.log(8), 0.8), 0, 90))
    pushes = int(rng.poisson(0.7))
    p = TRUE_WIN[s] * skill
    p *= 0.35 if stalled_days >= 21 else 1.0
    p *= 0.55 if pushes >= 2 else 1.0
    if seg == "SMB" and q >= PRICE_CHANGE:
        p *= 0.72
    won = rng.random() < min(p, 0.95)

    # the rep's own call: Commit, Best case or Pipeline
    lean = [0.0, 0.03, 0.12, 0.50, 0.80][s] * habit
    lean *= 0.6 if stalled_days >= 21 else 1.0
    cat = "Commit" if rng.random() < min(lean, 0.97) else ("Best case" if s >= 2 else "Pipeline")

    close = start + pd.Timedelta(days=int(rng.integers(SNAPSHOT_DAY + 1, 91)))
    row.update(stage=STAGES[s], forecast_category=cat, days_since_activity=stalled_days, close_date_pushes=pushes,
               close_date=close.date(),
               outcome="Won" if won else ("Slipped" if rng.random() < 0.55 else "Lost"))
    return row


def main():
    rng = np.random.default_rng(SEED)
    reps = roster()
    ids = iter(range(1, 100_000))
    deals, targets = [], []
    for q in QUARTERS:
        snap = q.start_time + pd.Timedelta(days=SNAPSHOT_DAY)
        for r in reps.itertuples():
            if r.hired > snap or (pd.notna(r.left) and r.left < q.start_time):
                continue
            share = ramp(months_between(r.hired, snap))
            targets.append(dict(quarter=str(q), rep=r.rep, target=QUOTA_PER_RAMPED_REP * max(share, 0.25)))
            for _ in range(rng.poisson(5.0 * share)):
                deals.append(make_deal(rng, q, r.rep, r.skill, r.commit_habit, share, ids, "won_before"))
            for _ in range(rng.poisson(16.0 * share)):
                deals.append(make_deal(rng, q, r.rep, r.skill, r.commit_habit, share, ids, "open"))
            for _ in range(rng.poisson(1.2 * share)):
                deals.append(make_deal(rng, q, r.rep, r.skill, r.commit_habit, share, ids, "late"))

    df = pd.DataFrame(deals)
    cur = df.quarter == str(CURRENT)
    # The current quarter has not ended: hide outcomes and deals not yet created
    df = df[~(cur & (df.stage == "Created after week 9"))].copy()
    cur = df.quarter == str(CURRENT)
    df.loc[cur & (df.stage != "Closed won"), "outcome"] = "Open"

    # Last week's view of the current quarter, for "what moved": some deals moved up a stage this week,
    # some were pushed out of the quarter, and some are new to the quarter's pipeline
    df["stage_last_week"] = df.stage.astype(object)
    df["in_quarter_last_week"] = pd.Series(True, index=df.index, dtype=object)
    idx = df.index[cur & df.stage.isin(STAGES[1:])]
    moved = rng.choice(idx, size=int(len(idx) * 0.10), replace=False)
    df.loc[moved, "stage_last_week"] = [STAGES[STAGES.index(s) - 1] for s in df.loc[moved, "stage"]]
    new = rng.choice(idx.difference(moved), size=6, replace=False)
    df.loc[new, "in_quarter_last_week"] = False
    out = rng.choice(idx.difference(moved).difference(new), size=8, replace=False)
    df.loc[out, "close_date"] = ((CURRENT + 1).start_time + pd.Timedelta(days=20)).date()
    df.loc[out, "close_date_pushes"] += 1
    df.loc[out, "outcome"] = "Pushed out this week"
    df.loc[~(df.quarter == str(CURRENT)), ["stage_last_week", "in_quarter_last_week"]] = [None, None]

    DATA.mkdir(exist_ok=True)
    df.to_csv(DATA / "opportunities.csv", index=False)
    reps.to_csv(DATA / "reps.csv", index=False)
    pd.DataFrame(targets).to_csv(DATA / "targets.csv", index=False)
    print(f"{len(df):,} deals over {len(QUARTERS)} quarters; current quarter {CURRENT}, "
          f"{(df.quarter == str(CURRENT)).sum()} deals")


if __name__ == "__main__":
    main()
