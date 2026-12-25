"""Load rider days and pick out groups of them."""

import csv
import gzip
from dataclasses import dataclass
from pathlib import Path

import numpy as np


@dataclass
class Days:
    city: np.ndarray
    rider: np.ndarray
    date: np.ndarray
    parcels: np.ndarray
    km: np.ndarray  # straight-line km, before the road factor
    hours: np.ndarray

    def __len__(self) -> int:
        return len(self.rider)

    def pick(self, mask: np.ndarray) -> "Days":
        return Days(**{k: v[mask] for k, v in vars(self).items()})

    def group(self, rule: dict) -> "Days":
        """The days of one city in some months, such as {"city": "Yantai", "months": [5, 6]}."""
        out = self.pick((self.city == rule["city"]) & np.isin(self.date.astype("datetime64[M]").astype(int) % 12 + 1, rule["months"]))
        if not len(out):
            raise ValueError(f"no days for {rule}")
        return out


def load(path: Path) -> Days:
    with gzip.open(path, "rt", encoding="utf8", newline="") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        raise ValueError(f"{path} is empty")

    def col(name, kind):
        return np.array([r[name] for r in rows], kind)

    return Days(col("city", str), col("rider", int), col("date", "datetime64[D]"), col("parcels", int), col("km", float), col("hours", float))
