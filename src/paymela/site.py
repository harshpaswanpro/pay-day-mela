"""Build the fair: one self-contained page with its data inside."""

import json
from pathlib import Path

import numpy as np

from .days import Days
from .plans import gross, take_home


def jars(d: Days, f: dict, cfg: dict, riders: int = 10, length: int = 12) -> dict:
    """Twelve dates in a row for ten riders drawn at random from those who worked at least 9 of them."""
    dates = np.datetime64("2022-09-05") + np.arange(length).astype("timedelta64[D]")
    part = d.pick(np.isin(d.date, dates))
    who, n = np.unique(part.rider, return_counts=True)
    chosen = np.sort(np.random.default_rng(cfg["seed"]).choice(who[n >= 9], riders, replace=False))
    rows = []
    for r in chosen:
        mine = part.pick(part.rider == r)
        pay = {k: gross(p, mine, cfg) for k, p in f["plans"].items()}
        net = {k: take_home(p, mine, cfg) for k, p in f["plans"].items()}
        at = {str(t): i for i, t in enumerate(mine.date)}
        rows.append(
            {
                "rider": int(r),
                "days": [
                    None
                    if str(t) not in at
                    else {
                        "n": int(mine.parcels[at[str(t)]]),
                        "pay": {k: round(float(v[at[str(t)]])) for k, v in pay.items()},
                        "net": {k: round(float(v[at[str(t)]])) for k, v in net.items()},
                    }
                    for t in dates
                ],
            }
        )
    return {"dates": [str(t) for t in dates], "riders": rows}


def sample(d: Days, f: dict, cfg: dict, n: int = 5000) -> list[list]:
    """Days for the live calculator: parcels, road km, long enough for the minimum or not, strong rider or not."""
    who, at = np.unique(d.rider, return_inverse=True)
    days = np.bincount(at)
    usual = np.bincount(at, gross(f["plans"]["flat"], d, cfg)) / days
    able = days >= cfg["strong_riders"]["min_days"]
    strong = (able & (usual >= np.quantile(usual[able], 1 - cfg["strong_riders"]["share"])))[at]
    k = np.sort(np.random.default_rng(cfg["seed"]).choice(len(d), n, replace=False))
    return [d.parcels[k].tolist(), (d.km[k] * cfg["road_factor"]).round(1).tolist(), (d.hours[k] >= cfg["guarantee_hours"]).astype(int).tolist(), strong[k].astype(int).tolist()]


def page_data(all_days: Days, f: dict, result: dict, rides: dict, cfg: dict) -> dict:
    later = all_days.group(cfg["tests"]["later"])
    keep = {k: v for k, v in result.items() if k != "search"}
    return {
        "days": len(all_days),
        "riders": len(np.unique(all_days.rider)),
        "petrol": cfg["petrol_per_km"],
        "road": cfg["road_factor"],
        "jars": jars(later, f, cfg),
        "rides": rides,
        "fit": sample(f["days"], f, cfg),
        "later": sample(later, f, cfg),
        "result": keep,
    }


def build(data: dict, out: Path) -> None:
    page = Path(__file__).with_name("site.html").read_text(encoding="utf8")
    text = json.dumps(data, separators=(",", ":")).replace("</", "<\\/")
    out.write_text(page.replace("/*DATA*/null", text), encoding="utf8", newline="\n")
