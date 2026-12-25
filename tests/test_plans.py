import numpy as np
import pytest

from paymela.plans import Plan, balance, gross, take_home

DAYS = [(1, "2022-05-02", 10, 10, 9), (1, "2022-05-03", 30, 20, 9), (2, "2022-05-02", 10, 10, 7.9)]


def test_minimum_needs_enough_hours(make, cfg):
    pay = gross(Plan("p", per_parcel=30, guarantee=450), make(DAYS), cfg)
    assert pay.tolist() == [450, 900, 300]


def test_minimum_starts_at_exactly_eight_hours(make, cfg):
    assert gross(Plan("p", per_parcel=1, guarantee=450), make([(1, "2022-05-02", 10, 0, 8)]), cfg)[0] == 450


def test_distance_pay_uses_road_km(make, cfg):
    pay = gross(Plan("p", per_km=5), make(DAYS), cfg)
    assert pay == pytest.approx([65, 130, 65])


def test_each_milestone_adds_its_bonus(make, cfg):
    d = make([(1, "2022-05-02", n, 0, 5) for n in (14, 15, 25)])
    assert gross(Plan("p", milestones=((15, 60), (25, 100))), d, cfg).tolist() == [0, 60, 160]


def test_petrol_comes_off_pay(make, cfg):
    d = make(DAYS)
    plan = Plan("p", per_parcel=40)
    assert gross(plan, d, cfg) - take_home(plan, d, cfg) == pytest.approx(2.47 * 1.3 * np.array([10, 20, 10]))


def test_every_plan_costs_the_same(fitted, cfg):
    for plan in fitted["plans"].values():
        assert gross(plan, fitted["days"], cfg).sum() == pytest.approx(fitted["budget"], rel=1e-6)


def test_a_plan_that_cannot_fit_the_budget_is_refused(make, cfg):
    with pytest.raises(ValueError, match="cost more than the budget"):
        balance(Plan("rich", guarantee=5000), make(DAYS), 1000, cfg)
