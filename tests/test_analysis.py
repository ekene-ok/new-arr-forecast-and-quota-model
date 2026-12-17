"""Run: python -m pytest tests"""
from pathlib import Path
import subprocess
import sys
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import forecast
import generate_data


def run(script):
    subprocess.run([sys.executable, f"src/{script}"], cwd=ROOT, check=True, capture_output=True)


def test_ramp_reaches_full_speed_in_four_months():
    assert generate_data.ramp(0) == 0 and generate_data.ramp(2) == 0.5 and generate_data.ramp(6) == 1


def test_pipeline_reproduces_headline_numbers():
    run("generate_data.py")
    run("run_analysis.py")
    h = pd.read_csv(ROOT / "results" / "headline_numbers.csv", index_col=0)["value"]
    assert int(float(h["deals"])) == 1_718
    assert float(h["miss_adjusted"]) == 0.06
    assert int(float(h["current_adjusted"])) == 2_176_470
    assert int(float(h["hires_needed"])) == 2


def test_adjusted_method_only_learns_from_earlier_quarters():
    bt = pd.read_csv(ROOT / "results" / "forecast_backtest.csv")
    quarters = sorted(pd.read_csv(ROOT / "data" / "opportunities.csv").quarter.unique())
    assert list(bt.quarter) == quarters[forecast.MIN_HISTORY:-1]


def test_stage_weights_overstate_every_quarter():
    bt = pd.read_csv(ROOT / "results" / "forecast_backtest.csv")
    assert (bt.stage_weighted_error > 0).all()


def test_more_hires_mean_more_capacity():
    c = pd.read_csv(ROOT / "results" / "capacity_by_hires.csv")
    assert c.capacity_p50.is_monotonic_increasing and c.chance_of_plan.is_monotonic_increasing


def test_brief_has_a_call_and_next_steps():
    run("make_docs.py")
    text = (ROOT / "docs" / "weekly_business_review.md").read_text()
    assert "## The call" in text and "## What to do next" in text and "1. **" in text


def test_commission_designs_pay_the_same_at_quota_and_annual_costs_less():
    import commission_plan
    assert commission_plan.tiered([0.5, 1.0])[1] == 1.0 and abs(commission_plan.tiered([1.2])[0] - 1.3) < 1e-9
    pay = pd.read_csv(ROOT / "results" / "commission_pay_by_attainment.csv").set_index("attainment")
    assert pay.loc[1.0, "flat_total_pay"] == pay.loc[1.0, "accelerated_total_pay"] == commission_plan.OTE
    cost = pd.read_csv(ROOT / "results" / "commission_cost_by_design.csv").set_index("design")
    assert cost.loc["flat", "team_commission_average"] < cost.loc["accelerated_annual", "team_commission_average"] \
        < cost.loc["accelerated_quarterly", "team_commission_average"]
