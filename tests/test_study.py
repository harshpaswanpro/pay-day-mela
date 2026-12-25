import numpy as np
import pytest

from paymela.checks import require
from paymela.days import Days
from paymela.plans import Plan
from paymela.study import cut_range, easing_off, fit, judge, staying_out
from paymela.vehicle import break_even_km, fleet_owner, rent_study


def test_published_days_pass_every_check(real):
    require(real)


def test_a_repeated_day_stops_the_run(make):
    with pytest.raises(ValueError, match="same day twice"):
        require(make([(1, "2022-05-02", 10, 10, 9)] * 2))


def test_later_days_never_change_the_plan(real, fitted, cfg):
    """Wipe out every day after the setting months: the rates and the line must not move."""
    d = Days(**{k: v.copy() for k, v in vars(real).items()})
    d.parcels[d.date >= np.datetime64("2022-08-01")] = 5
    again = fit(d, cfg)
    assert again["plans"] == fitted["plans"] and again["line"] == fitted["line"]


def test_chosen_plan_keeps_to_the_limit_for_strong_riders(fitted, cfg):
    ok = [r for r in fitted["table"] if r["strong_riders"] >= -cfg["search"]["most_strong_riders_may_lose"]]
    best = fitted["plans"]["chosen"]
    mine = next(r for r in ok if (r["per_km"], r["guarantee"]) == (best.per_km, best.guarantee))
    assert mine["hard_days"] == min(r["hard_days"] for r in ok)


def test_flat_pay_compared_with_itself_changes_nothing(real, fitted, cfg):
    flat = fitted["plans"]["flat"]
    d = real.group(cfg["tests"]["other_city"])
    j = judge(flat, flat, d, fitted["line"], cfg)
    assert j["cost"] == 0 and j["strong_riders"] == 0
    assert cut_range(flat, flat, d, fitted["line"], cfg, times=20) == [0, 0]


def test_easing_off_only_counts_topped_up_days(make, cfg):
    d = make([(1, "2022-05-02", 10, 0, 9), (1, "2022-05-03", 30, 0, 9)])
    plan = Plan("p", per_parcel=30, guarantee=450)
    # 1,350 rupees over 40 parcels, then over 38
    assert easing_off(plan, d, cfg, 0.2)["cost_per_parcel"] == pytest.approx(40 / 38 - 1, abs=1e-4)


def test_staying_out_longer_costs_more(make, cfg):
    d = make([(1, "2022-05-02", 10, 0, 7), (1, "2022-05-03", 10, 0, 3)])
    assert staying_out(Plan("p", per_parcel=30, guarantee=450), d, cfg) == pytest.approx(0.25)


def test_rent_weeks_start_on_monday(make, cfg):
    d = make([(1, "2022-05-01", 30, 10, 9), (1, "2022-05-02", 30, 10, 9), (1, "2022-05-08", 30, 10, 9)])
    r = rent_study(d, Plan("flat", per_parcel=40), cfg)
    assert r["weeks"] == 2 and r["days_worked"]["1"] == r["days_worked"]["2"] == 0.5
    assert break_even_km(cfg) == pytest.approx(728.7, abs=0.1)


def test_scooter_owner_sums():
    m = fleet_owner(1800, 44 / 52, 3500, 2200, 0, 4500)
    assert m == {"income": 6600, "cost": 5700, "profit": 900, "weeks_to_break_even": 3.17}
