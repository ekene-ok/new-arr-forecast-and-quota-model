"""Runs every query in sql/, the forecast test, the quota capacity model and the commission plan, and writes results/.

Run: python src/run_analysis.py   (makes the data first if it is missing)
"""
from pathlib import Path
import sys
import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA, SQL, RES = ROOT / "data", ROOT / "sql", ROOT / "results"
sys.path.insert(0, str(ROOT / "src"))
import forecast
import quota_capacity
import commission_plan


def load():
    if not (DATA / "opportunities.csv").exists():
        import generate_data
        generate_data.main()
    con = duckdb.connect()
    for t in ("opportunities", "reps", "targets"):
        con.execute(f"CREATE TABLE {t} AS SELECT * FROM read_csv_auto('{DATA / (t + '.csv')}')")
    return con


def main():
    con = load()
    RES.mkdir(exist_ok=True)
    out = {}
    for f in sorted(SQL.glob("*.sql")):
        df = con.execute(f.read_text()).df()
        stem = f.stem.split("_", 1)[1]
        df.to_csv(RES / f"{stem}.csv", index=False)
        out[stem] = df

    opps = pd.read_csv(DATA / "opportunities.csv")
    targets = pd.read_csv(DATA / "targets.csv")
    reps = pd.read_csv(DATA / "reps.csv")

    backtest, methods, current, deals = forecast.main(opps, targets)
    backtest.to_csv(RES / "forecast_backtest.csv", index=False)
    methods.to_csv(RES / "forecast_methods.csv", index=False)
    current.to_csv(RES / "current_forecast.csv", header=["value"])
    deals.to_csv(RES / "current_open_deals.csv", index=False)

    record, capacity, plan = quota_capacity.main(opps, reps)
    record.to_csv(RES / "ramped_rep_quarters.csv", index=False)
    capacity.to_csv(RES / "capacity_by_hires.csv", index=False)
    plan.to_csv(RES / "quota_plan.csv", header=["value"])

    comp_cost, comp_pay, comp = commission_plan.main(record, plan["full_year_quota_per_ramped_rep"])
    comp_cost.to_csv(RES / "commission_cost_by_design.csv", index=False)
    comp_pay.to_csv(RES / "commission_pay_by_attainment.csv", index=False)
    comp.to_csv(RES / "commission_plan.csv", header=["value"])

    m = methods.set_index("method")
    stage = out["win_rate_by_stage"].set_index("stage")
    warn = out["warning_signs"].set_index("warning")
    drift = out["price_change_drift"].set_index(["segment", "period"])
    reps_now = out["current_quarter_by_rep"]
    hyg = out["pipeline_hygiene"].set_index("issue")
    h = {
        "deals": len(opps),
        "quarters_tested": len(backtest),
        "miss_stage_weighted": m.loc["stage_weighted", "average_miss"],
        "miss_rep_commit": m.loc["rep_commit", "average_miss"],
        "miss_adjusted": m.loc["adjusted", "average_miss"],
        "bias_stage_weighted": m.loc["stage_weighted", "average_bias"],
        "bias_rep_commit": m.loc["rep_commit", "average_bias"],
        "within_10_adjusted": m.loc["adjusted", "quarters_within_10_percent"],
        "within_10_rep_commit": m.loc["rep_commit", "quarters_within_10_percent"],
        "contract_sent_won": stage.loc["Contract sent", "won_this_quarter"],
        "contract_sent_slipped": stage.loc["Contract sent", "slipped"],
        "commit_won_clean": warn.loc["1. No warning sign", "won_this_quarter"],
        "commit_won_stalled": warn.loc["2. No activity for 3+ weeks", "won_this_quarter"],
        "commit_won_pushed": warn.loc["3. Close date moved 2+ times", "won_this_quarter"],
        "smb_won_before": drift.loc[("SMB", "1. Before"), "won_this_quarter"],
        "smb_won_after": drift.loc[("SMB", "2. After price increase"), "won_this_quarter"],
        "midmarket_won_before": drift.loc[("Mid-market", "1. Before"), "won_this_quarter"],
        "midmarket_won_after": drift.loc[("Mid-market", "2. After price increase"), "won_this_quarter"],
        "current_target": current["target"],
        "current_won_by_week_9": current["won_by_week_9"],
        "current_stage_weighted": current["stage_weighted"],
        "current_rep_commit": current["rep_commit"],
        "current_adjusted": current["adjusted"],
        "current_adjusted_last_week": current["adjusted_last_week"],
        "current_gap": current["target"] - current["adjusted"],
        "current_p10": current["adjusted_p10"],
        "current_p90": current["adjusted_p90"],
        "chance_of_target": current["chance_of_hitting_target"],
        "stalled_commit_deals": int(reps_now.stalled_commit_deals.sum()),
        "stalled_commit_value": float(reps_now.stalled_commit_value.sum()),
        "reps_under_2x_coverage": int((reps_now.coverage < 2).sum()),
        "partner_not_marked_deals": int(hyg.loc["Partner named but not marked partner-sourced (all quarters)", "deals"]),
        "plan_2027": plan["plan_2027"],
        "capacity_p50_no_hires": plan["capacity_p50_no_hires"],
        "chance_of_plan_no_hires": plan["chance_of_plan_no_hires"],
        "hires_needed": plan["hires_needed_for_even_odds"],
        "chance_of_plan_with_hires": float(capacity.set_index("new_hires_in_january")
                                           .loc[plan["hires_needed_for_even_odds"], "chance_of_plan"]),
        "quota_per_ramped_rep": plan["full_year_quota_per_ramped_rep"],
        "median_rep_year": plan["median_won_per_ramped_rep_year"],
        "commission_base_rate": comp["base_rate"],
        "share_reps_at_or_above_quota": comp["share_reps_at_or_above_quota"],
        "cost_of_sales": comp["cost_of_sales_accelerated_annual"],
        "accelerators_annual_extra_vs_flat": comp["extra_annual_vs_flat_team"],
        "accelerators_quarterly_extra_vs_flat": comp["extra_quarterly_vs_flat_team"],
        "quarterly_paid_below_quota_share": comp["share_at_or_below_quota_paid_accelerators_quarterly"],
    }
    pd.Series(h).to_csv(RES / "headline_numbers.csv", header=["value"])
    for k, v in h.items():
        print(f"{k}: {v}")


if __name__ == "__main__":
    main()
