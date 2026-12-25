"""Set every plan to the same cost on three months, then see how it treats riders in months and a city it never saw."""

from dataclasses import asdict, replace

import numpy as np

from .days import Days
from .plans import Plan, balance, earned, gross, take_home
from .vehicle import rent_study


def rider_mean(d: Days, values: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    _, at = np.unique(d.rider, return_inverse=True)
    n = np.bincount(at)
    return np.bincount(at, values) / n, n


def judge(plan: Plan, flat: Plan, d: Days, hard_line: float, cfg: dict) -> dict:
    """The numbers a plan is judged on. Everything is compared with flat pay on the same days."""
    g, f, net = gross(plan, d, cfg), gross(flat, d, cfg), take_home(plan, d, cfg)
    mine, n = rider_mean(d, g)
    usual, _ = rider_mean(d, f)
    able = n >= cfg["strong_riders"]["min_days"]
    strong = able & (usual >= np.quantile(usual[able], 1 - cfg["strong_riders"]["share"]))
    spread = d.km / d.parcels
    far, near = spread >= np.quantile(spread, 0.75), spread <= np.quantile(spread, 0.25)
    hourly = net / d.hours
    topped = (d.hours >= cfg["guarantee_hours"]) & (earned(plan, d, cfg) < plan.guarantee)
    return {
        "days": len(d),
        "riders": int(len(n)),
        "hard_days": round(float((net < hard_line).mean()), 4),
        "cost": round(float(g.sum() / f.sum() - 1), 4),
        "strong_riders": round(float(mine[strong].mean() / usual[strong].mean() - 1), 4),
        "far_day_pay": round(float(np.median(hourly[far]) / np.median(hourly[near])), 3),
        "typical_day": round(float(np.median(net))),
        "topped_up": round(float(topped.mean()), 4),
    }


def choose(d: Days, flat: Plan, budget: float, hard_line: float, cfg: dict) -> tuple[Plan, list[dict]]:
    """Fewest hard days among plans that cost the same and take little from the strongest riders."""
    table = []
    for km in cfg["search"]["per_km"]:
        for floor in cfg["search"]["guarantee"]:
            p = balance(Plan("Chosen plan", per_km=km, guarantee=floor), d, budget, cfg)
            table.append({"plan": p, **judge(p, flat, d, hard_line, cfg)})
    ok = [r for r in table if r["strong_riders"] >= -cfg["search"]["most_strong_riders_may_lose"]]
    best = min(ok, key=lambda r: (r["hard_days"], r["plan"].per_km, r["plan"].guarantee))
    return best["plan"], [{"per_km": r["plan"].per_km, "guarantee": r["plan"].guarantee, "hard_days": r["hard_days"], "strong_riders": r["strong_riders"]} for r in table]


def fit(all_days: Days, cfg: dict) -> dict:
    """Budget, hard-day line and the plans, all from the fitting months only."""
    d = all_days.group(cfg["fit"])
    flat = Plan("Flat per parcel", per_parcel=float(cfg["flat_rate"]))
    budget = float(gross(flat, d, cfg).sum())
    line = cfg["hard_day_share"] * float(np.median(take_home(flat, d, cfg)))
    best, table = choose(d, flat, budget, line, cfg)
    plans = {
        "flat": flat,
        "milestones": balance(Plan("Bonus milestones", milestones=tuple(map(tuple, cfg["milestones"]))), d, budget, cfg),
        "distance": balance(Plan("Parcel plus distance", per_km=5.0), d, budget, cfg),
        "chosen": replace(best, name="Daily minimum" if not best.per_km else "Distance plus minimum"),
    }
    return {"days": d, "budget": budget, "line": line, "plans": plans, "table": table}


def cut_range(plan: Plan, flat: Plan, d: Days, line: float, cfg: dict, times: int = 1000) -> list[float]:
    """Likely range for the drop in hard days, drawing whole riders again so one rider's days stay together."""
    a, n = rider_mean(d, (take_home(plan, d, cfg) < line).astype(float))
    b, _ = rider_mean(d, (take_home(flat, d, cfg) < line).astype(float))
    pick = np.random.default_rng(cfg["seed"]).integers(0, len(n), (times, len(n)))
    drop = 1 - (a * n)[pick].sum(1) / (b * n)[pick].sum(1)
    return [round(float(v), 3) for v in np.quantile(drop, [0.025, 0.975])]


def easing_off(plan: Plan, d: Days, cfg: dict, fewer: float) -> dict:
    """If riders on a topped-up day delivered fewer parcels, their pay would not change but each parcel would cost more."""
    pay = gross(plan, d, cfg)
    topped = (d.hours >= cfg["guarantee_hours"]) & (earned(plan, d, cfg) < plan.guarantee)
    parcels = d.parcels - fewer * d.parcels * topped
    return {"fewer_parcels": fewer, "cost_per_parcel": round(float((pay.sum() / parcels.sum()) / (pay.sum() / d.parcels.sum()) - 1), 4)}


def staying_out(plan: Plan, d: Days, cfg: dict) -> float:
    """Extra cost if every rider already out 6 hours stayed on, without another parcel, until the guarantee applied."""
    near = (d.hours >= 6) & (d.hours < cfg["guarantee_hours"])
    pay = gross(plan, d, cfg)
    return round(float(np.where(near, np.maximum(pay, plan.guarantee), pay).sum() / pay.sum() - 1), 4)


def study(all_days: Days, cfg: dict) -> dict:
    f = fit(all_days, cfg)
    plans, line = f["plans"], f["line"]
    groups = {"fit": f["days"]} | {k: all_days.group(v) for k, v in cfg["tests"].items()}
    results = {k: {name: judge(p, plans["flat"], g, line, cfg) for name, p in plans.items()} for k, g in groups.items()}
    best, later = plans["chosen"], groups["later"]
    drop = {k: round(1 - results[k]["chosen"]["hard_days"] / results[k]["flat"]["hard_days"], 3) for k in groups}
    other = {}
    for name, change in {
        "petrol_half": {"petrol_per_km": cfg["petrol_per_km"] / 2},
        "petrol_double": {"petrol_per_km": cfg["petrol_per_km"] * 2},
        "hard_line_50": {"hard_day_share": 0.5},
        "hard_line_70": {"hard_day_share": 0.7},
        "hours_6": {"guarantee_hours": 6},
        "hours_10": {"guarantee_hours": 10},
    }.items():
        c = {**cfg, **change}
        g = fit(all_days, c)
        a, b = (judge(g["plans"][k], g["plans"]["flat"], later, g["line"], c) for k in ("flat", "chosen"))
        other[name] = {
            "fewer_hard_days": round(1 - b["hard_days"] / a["hard_days"], 3),
            "plan": asdict(g["plans"]["chosen"]),
            "strong_riders": b["strong_riders"],
            "cost": b["cost"],
        }
    return {
        "hard_line": round(line),
        "budget_per_parcel": cfg["flat_rate"],
        "plans": {k: {**asdict(p), "per_parcel": round(p.per_parcel, 2)} for k, p in plans.items()},
        "groups": results,
        "fewer_hard_days": drop,
        "range": {k: cut_range(best, plans["flat"], g, line, cfg) for k, g in groups.items() if k != "fit"},
        "easing_off": [easing_off(best, later, cfg, s) for s in (0.1, 0.2, 0.3)],
        "staying_out": staying_out(best, later, cfg),
        "other_settings": other,
        "search": f["table"],
        "rent": rent_study(all_days.group(cfg["fit"] | {"months": [5, 6, 7, 8, 9, 10]}), plans["flat"], cfg),
    }
