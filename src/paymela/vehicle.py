"""Own petrol bike or rented scooter? And weekly rent or daily rent?"""

import numpy as np

from .days import Days
from .plans import Plan, gross


def break_even_km(cfg: dict) -> float:
    """Road km in a six-day week at which weekly rent equals the petrol it replaces."""
    return cfg["vehicle"]["rent_per_week"] / cfg["petrol_per_km"]


def rider_weeks(d: Days) -> tuple[np.ndarray, np.ndarray]:
    """Row number of each day's rider-week, and the days worked in each week."""
    week = (d.date.astype(int) + 3) // 7  # weeks start on Monday
    _, at = np.unique(np.stack([d.rider, week]), axis=1, return_inverse=True)
    at = at.ravel()
    return at, np.bincount(at)


def rent_study(d: Days, flat: Plan, cfg: dict) -> dict:
    at, days = rider_weeks(d)
    pay = np.bincount(at, gross(flat, d, cfg))
    week, day = cfg["vehicle"]["rent_per_week"], cfg["vehicle"]["rent_per_day"]
    km = np.bincount(at, d.km * cfg["road_factor"])
    return {
        "weeks": len(days),
        "days_worked": {str(k): round(float((days == k).mean()), 3) for k in range(1, 8)},
        "break_even_km_a_week": round(break_even_km(cfg)),
        "weeks_past_break_even": round(float((km >= break_even_km(cfg)).mean()), 4),
        "daily_rent_cheaper": round(float((days * day < week).mean()), 3),
        "rent_over_half_of_pay": {"weekly": round(float((week > pay / 2).mean()), 3), "daily": round(float((days * day > pay / 2).mean()), 3)},
        "same_income_day_rate": round(float(week * len(days) / days.sum())),
    }


def fleet_owner(rent_per_week: float, weeks_rented: float, emi_per_month: float, upkeep_per_month: float, commission: float, rider_pay_per_week: float) -> dict:
    """Monthly money from one scooter, with rent plus a share of what its rider earns. All inputs are the user's own."""
    weeks = weeks_rented * 52 / 12
    income = weeks * (rent_per_week + commission * rider_pay_per_week)
    cost = emi_per_month + upkeep_per_month
    return {"income": round(income), "cost": round(cost), "profit": round(income - cost), "weeks_to_break_even": round(cost / (rent_per_week + commission * rider_pay_per_week), 2)}
