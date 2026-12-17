"""Charts for the README, from results/. Run with CHART_THEME=dark as well for the dark-mode versions."""
from pathlib import Path
import sys
import matplotlib
import pandas as pd

matplotlib.rcParams["text.parse_math"] = False   # dollar signs are money, not maths
sys.path.insert(0, str(Path(__file__).resolve().parent))
import brand_style as b

ROOT = Path(__file__).resolve().parents[1]
RES, OUT = ROOT / "results", ROOT / "charts"
HL = b.PROJECT["new-arr-forecast-and-quota-model"]
SRC = "made-up Tidewell pipeline, 1,718 deals over nine quarters, Q4 2024 to Q4 2026"


def behind_labels(ax):
    """Let a reference line pass behind the value labels instead of through them."""
    for t in ax.texts:
        t.set_bbox(dict(facecolor=b.SURFACE, edgecolor="none", pad=3))
        t.set_zorder(4)


def money(v):
    return f"${v / 1e6:.2f}M" if abs(v) >= 1e6 else f"${v / 1e3:.0f}K"


def main():
    OUT.mkdir(exist_ok=True)
    h = pd.read_csv(RES / "headline_numbers.csv", index_col=0)["value"].astype(float)

    # 1. This quarter's call against target
    target = h["current_target"]
    vals = [h["current_adjusted"], h["current_rep_commit"], h["current_stage_weighted"]]
    fig, ax = b.chart(height=4.4, label_in=2.1)
    b.titles(fig, f"This quarter will likely land {money(h['current_gap'])} short of the {money(target)} target",
             "New ARR forecast for Q4 2026, made in week 9 of 13, three ways")
    b.hbar(ax, ["Adjusted forecast", "Reps' Commit", "HubSpot stage weights"], vals, {0}, money, HL, room=0.35,
           xmax=max(vals) * 1.05,
           sublabels=["how similar deals really closed", "deals reps say will close", "default chance per stage"])
    ax.axvline(target, color=b.INK, linewidth=1, linestyle=(0, (2, 2)), zorder=1)
    ax.text(target, 2.62, f"Target {money(target)}", ha="center", va="bottom", fontsize=10, color=b.INK)
    b.note_after(ax, money(vals[0]), f"likely range {money(h['current_p10'])} to {money(h['current_p90'])}")
    behind_labels(ax)
    b.credit(fig, SRC)
    b.save(fig, OUT / "01_this_quarter_call.png")

    # 2. Which forecast method lands closest, over six past quarters
    m = pd.read_csv(RES / "forecast_methods.csv").set_index("method")
    order = ["adjusted", "rep_commit", "stage_weighted"]
    fig, ax = b.chart(height=4.2, label_in=2.1)
    b.titles(fig, f"Adjusting for deals that slip cut the average forecast miss to {h['miss_adjusted']:.0%}",
             "Average gap between the week 9 forecast and the final result, six past quarters")
    b.hbar(ax, ["Adjusted forecast", "Reps' Commit", "HubSpot stage weights"], [m.loc[k, "average_miss"] for k in order],
           {0}, lambda v: f"{v:.0%}", HL, room=0.55,
           sublabels=["how similar deals really closed", "deals reps say will close", "default chance per stage"])
    b.note_after(ax, f"{h['miss_adjusted']:.0%}", f"within 10% in {int(h['within_10_adjusted'])} of 6 quarters")
    b.note_after(ax, f"{h['miss_stage_weighted']:.0%}", "too high every quarter")
    b.credit(fig, SRC)
    b.save(fig, OUT / "02_forecast_accuracy.png")

    # 3. Stage probabilities against what actually closed
    s = pd.read_csv(RES / "win_rate_by_stage.csv").iloc[::-1]
    fig, ax = b.chart(height=5.0, label_in=2.3)
    cs = s.set_index("stage").loc["Contract sent"]
    b.titles(fig, f"Deals at Contract sent closed in the quarter {cs.won_this_quarter:.0%} of the time, not 90%",
             "Open deals in week 9: HubSpot's default chance against the share that closed that quarter")
    b.paired_hbar(ax, list(s.stage), list(s.hubspot_probability), list(s.won_this_quarter), {0},
                  lambda v: f"{v:.0%}", HL, names=("HubSpot assumes", "Actually closed"))
    b.credit(fig, SRC)
    b.save(fig, OUT / "03_stage_probability_vs_actual.png")

    # 4. Warning signs on Commit deals
    w = pd.read_csv(RES / "warning_signs.csv")
    labels = [x.split(". ")[1] for x in w.warning]
    fig, ax = b.chart(height=4.6, label_in=2.5)
    b.titles(fig, f"Commit deals with no activity for 3+ weeks closed only {h['commit_won_stalled']:.0%} of the time",
             "Share of past Commit deals that closed in the quarter, by warning sign in week 9")
    b.hbar(ax, labels, list(w.won_this_quarter), {1}, lambda v: f"{v:.0%}", HL, room=0.2,
           sublabels=[f"{n} deals" for n in w.deals])
    b.credit(fig, SRC)
    b.save(fig, OUT / "04_commit_warning_signs.png")

    # 5. Price change
    d = pd.read_csv(RES / "price_change_drift.csv").set_index(["segment", "period"])["won_this_quarter"]
    fig, ax = b.chart(height=3.8, label_in=1.4)
    b.titles(fig, "Small-company deals close less often since the April price increase",
             "Share of late-stage deals in week 9 that closed in the quarter")
    b.paired_hbar(ax, ["Small companies", "Mid-market"],
                  [d[("SMB", "1. Before")], d[("Mid-market", "1. Before")]],
                  [d[("SMB", "2. After price increase")], d[("Mid-market", "2. After price increase")]],
                  {0}, lambda v: f"{v:.0%}", HL, names=("Before April 2026", "Since"))
    ax.patches[3].set_color(b.MUTED)       # mid-market is context: no drop, and a small sample since April
    b.credit(fig, SRC)
    b.save(fig, OUT / "05_price_change.png")

    # 6. 2027 capacity by number of hires
    c = pd.read_csv(RES / "capacity_by_hires.csv")
    plan = h["plan_2027"]
    hires = int(h["hires_needed"])
    fig, ax = b.chart(height=4.8, label_in=1.6, xaxis=False)
    b.titles(fig, f"The team needs {hires} more reps in January to make 2027's plan more likely than not",
             "Likely new ARR in 2027, with the low and high end (1 in 10 years either side)")
    labels = [f"{int(n)} new hires" if n != 1 else "1 new hire" for n in c.new_hires_in_january]
    labels[0] = "No new hires"
    b.dotrange(ax, labels, list(c.capacity_p50), list(c.capacity_p10), list(c.capacity_p90),
               {hires}, money, HL, xlim=(8.2e6, 14.2e6), zero=False,
               sublabels=[f"{p:.0%} chance of plan" for p in c.chance_of_plan])
    ax.axvline(plan, color=b.INK, linewidth=1, linestyle=(0, (2, 2)), zorder=1)
    behind_labels(ax)
    ax.text(plan, len(c) - 0.35, f"Plan {money(plan)}", ha="center", va="bottom", fontsize=10, color=b.INK)
    b.credit(fig, SRC)
    b.save(fig, OUT / "06_capacity_2027.png")

    # 7. 2027 commission plan: what accelerators cost, measured over the year or each quarter
    cp = pd.read_csv(RES / "commission_plan.csv", index_col=0)["value"].astype(float)
    annual, quarterly = cp["extra_annual_vs_flat_team"], cp["extra_quarterly_vs_flat_team"]
    fig, ax = b.chart(height=3.6, label_in=2.6)
    b.titles(fig, f"Quarterly accelerators would cost {quarterly / annual:.1f} times as much as annual ones",
             "Extra commission a year for 10 ramped reps, against one flat rate on every dollar")
    b.hbar(ax, ["Measured each quarter", "Measured over the year"], [quarterly, annual], {0},
           lambda v: f"+{money(v)}", HL, room=1.1,
           sublabels=["rates step up above each quarter's quota", "rates step up above the annual quota"])
    b.note_after(ax, f"+{money(quarterly)}",
                 f"{cp['share_at_or_below_quota_paid_accelerators_quarterly']:.0%} of reps at or under quota get some")
    b.credit(fig, SRC)
    b.save(fig, OUT / "07_commission_accelerators.png")


if __name__ == "__main__":
    main()
