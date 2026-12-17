"""Writes the weekly business review brief, next year's quota plan and commission plan from results/.

Run: python src/make_docs.py   (after src/run_analysis.py)
"""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RES, DOCS = ROOT / "results", ROOT / "docs"


def money(v):
    v = float(v)
    return f"${v / 1e6:.2f}M" if abs(v) >= 1e6 else f"${v / 1e3:.0f}K"


def pct(v):
    return f"{float(v):.0%}"


def brief(h, reps, deals, moved, stage):
    gap = float(h["current_gap"])
    stalled = deals[deals.stalled & (deals.forecast_category == "Commit")].sort_values("amount", ascending=False)
    low = reps[reps.coverage < 2].sort_values("coverage")
    m = moved.set_index("change")
    change = float(h["current_adjusted"]) - float(h["current_adjusted_last_week"])
    cs = stage.set_index("stage").loc["Contract sent"]

    # Priority deals: each rep's three open deals with the most expected value and no warning sign
    clean = deals[~deals.stalled & ~deals.pushed_twice].sort_values("expected_value", ascending=False)
    top = clean.groupby("rep").head(3).sort_values(["rep", "expected_value"], ascending=[True, False])

    lines = [
        "# Weekly business review: new business, week 9 of Q4 2026",
        "",
        "Tidewell (made-up company and data) | Prepared for the Director of Sales | 30 November 2026",
        "",
        "## The call",
        "",
        f"**Commit to {money(h['current_adjusted'])} in new ARR, {money(gap)} short of the {money(h['current_target'])} target.** "
        f"The likely range is {money(h['current_p10'])} to {money(h['current_p90'])}, and the chance of reaching target "
        f"from here is about {pct(h['chance_of_target'])}.",
        "",
        f"HubSpot's stage-weighted number says {money(h['current_stage_weighted'])}. Don't use it: over the last six quarters it ran "
        f"{pct(h['bias_stage_weighted'])} high on average, because deals at Contract sent close in the quarter "
        f"{pct(cs.won_this_quarter)} of the time, not 90%. Rep Commit adds up to {money(h['current_rep_commit'])}, "
        f"which has run about {pct(abs(float(h['bias_rep_commit'])))} low.",
        "",
        "## What moved this week",
        "",
        f"- **Forecast {'up' if change >= 0 else 'down'} {money(abs(change))}** to {money(h['current_adjusted'])}",
        f"- **{int(m.loc['Moved up a stage', 'deals'])} deals moved up a stage** ({money(m.loc['Moved up a stage', 'value'])} in pipeline)",
        f"- **{int(m.loc['Pushed out to next quarter', 'deals'])} deals were pushed to Q1** ({money(m.loc['Pushed out to next quarter', 'value'])})",
        f"- **{int(m.loc['New to this quarter', 'deals'])} deals joined this quarter** ({money(m.loc['New to this quarter', 'value'])})",
        "",
        "## Risks",
        "",
        f"- **{len(stalled)} Commit deals have had no activity for three weeks or more** ({money(stalled.amount.sum())}). "
        f"In past quarters, Commit deals like these closed {pct(h['commit_won_stalled'])} of the time, against "
        f"{pct(h['commit_won_clean'])} for active ones",
        f"- **{len(low)} reps have less than twice their remaining target in open pipeline:** "
        + ", ".join(f"{r.rep} ({r.coverage:.1f}x)" for r in low.itertuples()),
        f"- **Small-company deals close less often since the April price increase:** {pct(h['smb_won_before'])} of late-stage "
        f"deals closed in the quarter before, {pct(h['smb_won_after'])} since. Mid-market deals have not dropped",
        "",
        "## What to do next",
        "",
        f"1. **Review the {len(stalled)} stalled Commit deals with their reps by Wednesday.** Get a meeting booked or move "
        "the deal to Best case, so Commit means Commit",
        "2. **Work the priority list below.** Each rep's three biggest open deals with no warning signs carry most of the "
        "realistic upside",
        f"3. **Start Q1 pipeline now for {', '.join(low.rep)}.** Their open deals are thin against what's left of "
        "their target, so any shortfall will carry into Q1 unless new deals start this month",
        "4. **Take the small-company close rate to Marketing and Finance.** Decide whether the price increase needs a "
        "small-company package or a different discount rule before Q1 quotas are set",
        "",
        "### Commit deals with no recent activity",
        "",
        "| Deal | Rep | Stage | Amount | Days since activity |",
        "|---|---|---|---|---|",
        *[f"| {r.deal_id} | {r.rep} | {r.stage} | {money(r.amount)} | {r.days_since_activity} |" for r in stalled.itertuples()],
        "",
        "### Priority deals by rep",
        "",
        "The three open deals per rep with the most expected value and no warning sign.",
        "",
        "| Rep | Deal | Stage | Amount | Chance this quarter |",
        "|---|---|---|---|---|",
        *[f"| {r.rep} | {r.deal_id} | {r.stage} | {money(r.amount)} | {pct(r.adjusted_probability)} |" for r in top.itertuples()],
        "",
        "Chance this quarter: how often similar deals closed in the quarter over the last four quarters.",
        "",
    ]
    return "\n".join(lines)


def quota_doc(plan, cap):
    p = plan
    rows = [f"| {int(r.new_hires_in_january)} | {int(r.reps)} | {money(r.capacity_p10)} | {money(r.capacity_p50)} | "
            f"{money(r.capacity_p90)} | {pct(r.chance_of_plan)} |" for r in cap.itertuples()]
    hires = int(float(p["hires_needed_for_even_odds"]))
    lines = [
        "# 2027 new business plan: capacity and quotas",
        "",
        "Tidewell (made-up company and data) | Prepared for the Director of Sales and FP&A",
        "",
        "## The short version",
        "",
        f"- **The current team of {int(float(p['reps_today']))} reps is likely to bring in about {money(p['capacity_p50_no_hires'])}**, "
        f"against a plan of {money(p['plan_2027'])}. The chance of reaching plan with no new hires is about "
        f"{pct(p['chance_of_plan_no_hires'])}",
        f"- **Hiring {hires} reps in January** makes the plan more likely than not",
        f"- **A fair full-year quota for a ramped rep is about {money(p['full_year_quota_per_ramped_rep'])}**, close to what a "
        f"typical ramped rep won in a year ({money(p['median_won_per_ramped_rep_year'])}). New hires carry a lower first-year "
        "quota while they ramp",
        "",
        "## Capacity by number of January hires",
        "",
        "| New hires | Reps | Low (1 in 10) | Likely | High (1 in 10) | Chance of plan |",
        "|---|---|---|---|---|---|",
        *rows,
        "",
        "## How it was worked out",
        "",
        f"- Each rep's quarter is drawn from the {int(float(p['ramped_rep_quarters_in_record']))} quarters that fully ramped reps "
        "actually worked in the last two years",
        "- New reps take four months to reach full speed; about 15% of reps leave each year and are replaced two months later",
        "- Quotas add up to 10% more than the plan, so the plan survives a few reps missing",
        "",
        "## Before launch",
        "",
        "1. Agree the hiring plan with Finance before quotas go out, because quotas without the hires would be set above what reps have shown they can carry",
        "2. Model the price change: if small-company deals keep closing less often, lower the plan or move pipeline targets toward mid-market",
        "3. Re-run this model each quarter with actual results and update hiring",
        "",
    ]
    return "\n".join(lines)


def commission_doc(c, cost, pay, h):
    c = c.astype(float)
    rate = c["base_rate"]
    quota = c["quota"]
    d = cost.set_index("design")
    bands = [("Up to 100% of quota", f"$0 to {money(quota)}", rate),
             ("100% to 150%", f"{money(quota)} to {money(quota * 1.5)}", rate * 1.5),
             ("Above 150%", f"above {money(quota * 1.5)}", rate * 2)]
    lines = [
        "# 2027 commission plan: account executives",
        "",
        "Tidewell (made-up company and data) | Prepared for the Director of Sales, FP&A and HR",
        "",
        "## The short version",
        "",
        f"- **On-target pay of {money(c['ote'])}, split 50/50:** {money(c['base_salary'])} base salary and "
        f"{money(c['target_commission'])} in commission at the full-year quota of {money(quota)}. That is "
        f"{rate:.2%} of every dollar of new ARR up to quota",
        "- **Higher rates above quota, with no cap:** 1.5 times the rate from 100% to 150% of quota, 2 times above that",
        f"- **Measure the higher rates on the year to date, never quarter by quarter.** Quarterly measurement would add "
        f"{money(c['extra_quarterly_vs_flat_team'])} a year against {money(c['extra_annual_vs_flat_team'])}, because "
        f"{pct(c['share_at_or_below_quota_paid_accelerators_quarterly'])} of reps who finish the year at or under quota "
        "would still collect them for one strong quarter",
        f"- **Total sales pay comes to about {c['cost_of_sales_accelerated_annual']:.1%} of the new ARR it brings in**, "
        f"against {d.loc['flat', 'cost_of_sales']:.1%} for a flat rate",
        f"- **Expect fewer than half of reps to reach quota ({pct(c['share_reps_at_or_above_quota'])})**. A quota of "
        f"{money(c['quota_for_60_percent_at_quota'])} would put 60% there, but the plan needs {money(quota)} unless the "
        "hiring plan grows",
        "",
        "## Rates",
        "",
        "| Year-to-date new ARR | In dollars | Commission on each dollar in this band |",
        "|---|---|---|",
        *[f"| {a} | {b_} | {r:.2%} |" for a, b_, r in bands],
        "",
        "## What a rep earns",
        "",
        "| Share of quota | New ARR | Total pay, flat rate | Total pay, this plan |",
        "|---|---|---|---|",
        *[f"| {pct(r.attainment)} | {money(r.new_arr)} | {money(r.flat_total_pay)} | {money(r.accelerated_total_pay)} |"
          for r in pay.itertuples()],
        "",
        "## Cost for 10 ramped reps, by design",
        "",
        "| Design | Commission a year | Pay as a share of new ARR | Rate paid on sales above quota |",
        "|---|---|---|---|",
        *[f"| {n} | {money(d.loc[k, 'team_commission_average'])} | {d.loc[k, 'cost_of_sales']:.1%} | "
          f"{d.loc[k, 'commission_per_dollar_above_quota']:.1%} |"
          for k, n in [("flat", "One flat rate"), ("accelerated_annual", "Higher rates, measured on the year (this plan)"),
                       ("accelerated_quarterly", "Higher rates, measured each quarter")]],
        "",
        "## Rules",
        "",
        "1. **When it's earned:** on the signed contract, on first-year new ARR only. A multi-year deal counts its first year",
        "2. **When it's paid:** each quarter, on year-to-date new ARR. Higher rates start once the year-to-date total passes "
        "the annual quota, so one big quarter doesn't pay them early",
        "3. **Clawback:** if a customer cancels or doesn't pay within 90 days, the commission comes back off the next payment",
        f"4. **Partner deals:** paid at the same rates, but only once the deal is marked partner-sourced and names the "
        f"partner. Today {int(float(h['partner_not_marked_deals']))} deals name a partner without the mark, so this rule "
        "fixes the reporting gap without extra admin",
        "5. **New hires:** same rates, with a quota that builds over the first four months as they ramp",
        "6. **Leavers:** paid on deals signed before their last day, subject to the clawback rule",
        "",
        "## How it was worked out",
        "",
        f"- {int(c['rep_years_simulated']):,} rep years, each built from four quarters drawn from what fully ramped reps "
        "actually won over the last two years",
        "- On-target pay of $200K and the 50/50 split are assumptions for a mid-market software sales role; change them in "
        "`src/commission_plan.py` and re-run",
        "",
        "## Before launch",
        "",
        "1. **Finance signs off the cost** alongside the hiring plan",
        "2. **HR reviews the plan document** and every rep signs it before 1 January",
        "3. **Test the payout math on 2026 deals** in the commission tool before the first payment, and fix any deal the "
        "tool credits differently from the CRM",
        "4. **Check at mid-year:** if fewer than 40% of reps are on pace, revisit the quotas, not the rates",
        "",
    ]
    return "\n".join(lines)


def main():
    DOCS.mkdir(exist_ok=True)
    h = pd.read_csv(RES / "headline_numbers.csv", index_col=0)["value"]
    reps = pd.read_csv(RES / "current_quarter_by_rep.csv")
    deals = pd.read_csv(RES / "current_open_deals.csv")
    moved = pd.read_csv(RES / "what_moved_this_week.csv")
    stage = pd.read_csv(RES / "win_rate_by_stage.csv")
    (DOCS / "weekly_business_review.md").write_text(brief(h, reps, deals, moved, stage))
    plan = pd.read_csv(RES / "quota_plan.csv", index_col=0)["value"]
    cap = pd.read_csv(RES / "capacity_by_hires.csv")
    (DOCS / "quota_plan_2027.md").write_text(quota_doc(plan, cap))
    comp = pd.read_csv(RES / "commission_plan.csv", index_col=0)["value"]
    cost = pd.read_csv(RES / "commission_cost_by_design.csv")
    pay = pd.read_csv(RES / "commission_pay_by_attainment.csv")
    (DOCS / "commission_plan_2027.md").write_text(commission_doc(comp, cost, pay, h))
    print("docs/weekly_business_review.md, docs/quota_plan_2027.md and docs/commission_plan_2027.md written")


if __name__ == "__main__":
    main()
