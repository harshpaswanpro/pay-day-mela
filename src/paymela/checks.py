"""Data checks. A failed check stops the run, so a bad file never sets anyone's pay."""

import numpy as np

from .days import Days


def run_checks(d: Days) -> list[tuple[str, bool]]:
    key = np.stack([d.rider, d.date.astype(int)])
    return [
        ("there are rider days", len(d) > 0),
        ("no rider has the same day twice", np.unique(key, axis=1).shape[1] == len(d)),
        ("every day has at least 5 parcels", bool((d.parcels >= 5).all())),
        ("every day is 4 to 24 hours long", bool(((d.hours >= 4) & (d.hours <= 24)).all())),
        ("distances are numbers and not negative", bool((np.isfinite(d.km) & (d.km >= 0)).all())),
        ("very long days are rare", float(np.mean(d.km > 150)) < 0.01),
        ("a rider belongs to one city", len(np.unique(np.stack([d.rider.astype(str), d.city]), axis=1).T) == len(np.unique(d.rider))),
    ]


def require(d: Days) -> None:
    bad = [name for name, ok in run_checks(d) if not ok]
    if bad:
        raise ValueError("data check failed: " + "; ".join(bad))
