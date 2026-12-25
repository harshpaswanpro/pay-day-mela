"""Pay plans, and the per-parcel rate that makes a plan cost exactly what the budget allows."""

from dataclasses import dataclass, replace

import numpy as np

from .days import Days


@dataclass(frozen=True)
class Plan:
    name: str
    per_parcel: float = 0.0
    per_km: float = 0.0
    guarantee: float = 0.0  # least gross pay for a day with enough hours
    milestones: tuple = ()  # (parcels, bonus) pairs


def earned(plan: Plan, d: Days, cfg: dict) -> np.ndarray:
    """Pay from work alone, before any guarantee."""
    pay = plan.per_parcel * d.parcels + plan.per_km * d.km * cfg["road_factor"]
    for parcels, bonus in plan.milestones:
        pay = pay + bonus * (d.parcels >= parcels)
    return pay


def gross(plan: Plan, d: Days, cfg: dict) -> np.ndarray:
    pay = earned(plan, d, cfg)
    return np.where(d.hours >= cfg["guarantee_hours"], np.maximum(pay, plan.guarantee), pay)


def take_home(plan: Plan, d: Days, cfg: dict) -> np.ndarray:
    """Gross pay less the petrol the day needed."""
    return gross(plan, d, cfg) - cfg["petrol_per_km"] * cfg["road_factor"] * d.km


def balance(plan: Plan, d: Days, budget: float, cfg: dict) -> Plan:
    """Find the per-parcel rate at which these days cost the budget. Cost only rises with the rate, so halving works."""
    if gross(replace(plan, per_parcel=0.0), d, cfg).sum() > budget:
        raise ValueError(f"{plan.name}: distance pay and guarantee alone cost more than the budget")
    low, high = 0.0, budget / d.parcels.sum()
    for _ in range(60):
        mid = (low + high) / 2
        low, high = (low, mid) if gross(replace(plan, per_parcel=mid), d, cfg).sum() > budget else (mid, high)
    return replace(plan, per_parcel=low)
