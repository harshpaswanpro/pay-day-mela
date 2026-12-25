from pathlib import Path

import numpy as np
import pytest
import yaml

from paymela.days import Days, load
from paymela.study import fit

ROOT = Path(__file__).parents[1]


@pytest.fixture(scope="session")
def cfg():
    return yaml.safe_load((ROOT / "config.yml").read_text(encoding="utf8"))


@pytest.fixture(scope="session")
def real():
    return load(ROOT / "data/days.csv.gz")


@pytest.fixture(scope="session")
def fitted(real, cfg):
    return fit(real, cfg)


@pytest.fixture
def make():
    """Build days from (rider, date, parcels, km, hours)."""

    def build(rows, city="Chongqing"):
        r, t, n, km, h = zip(*rows, strict=True)
        return Days(np.array([city] * len(rows)), np.array(r), np.array(t, "datetime64[D]"), np.array(n), np.array(km, float), np.array(h, float))

    return build
