import json

import duckdb
import numpy as np
import pytest

from paymela.days import load
from paymela.extract import tables


def write(path, rows):
    """rows: rider, order, day, taken, delivered, x, y, hub x, hub y"""
    con = duckdb.connect()
    con.execute(
        "create table t (city varchar, courier_id int, order_id int, accept_time varchar, delivery_time varchar, delivery_gps_lng double, delivery_gps_lat double, accept_gps_lng double, accept_gps_lat double)"
    )
    con.executemany("insert into t values ('Chongqing', ?, ?, ?, ?, ?, ?, ?, ?)", [[r, o, f"{d} {a}:00", f"{d} {b}:00", x, y, hx, hy] for r, o, d, a, b, x, y, hx, hy in rows])
    con.execute(f"copy t to '{path.as_posix()}' (format parquet)")


def day(rider=1, date="05-02", n=6, step=0.01, hub=(106.0, 29.0)):
    return [(rider, 100 * rider + i, date, "08:00", f"{10 + i}:30", 106.0, 29.0 + step * (i + 1), *hub) for i in range(n)]


def result(tmp_path, rows):
    write(tmp_path / "d.parquet", rows)
    con = duckdb.connect()
    tables(con, tmp_path / "d.parquet")
    return con.execute("select rider, parcels, km, hours from days order by rider").fetchall()


def test_a_day_runs_from_the_hub_and_back(tmp_path):
    [(rider, parcels, km, hours)] = result(tmp_path, day())
    assert (rider, parcels, hours) == (1, 6, 7.5)
    assert km == pytest.approx(12 * 1.112, rel=0.01)  # out six steps of 1.11 km, and straight back


def test_a_missing_hub_does_not_add_distance(tmp_path):
    [(_, _, km, _)] = result(tmp_path, day(hub=(0.0, 0.0)))
    assert km == pytest.approx(5 * 1.112, rel=0.01)


def test_a_gps_jump_is_ignored(tmp_path):
    rows = day()
    rows[3] = (*rows[3][:5], 110.0, 35.0, *rows[3][7:])
    [(_, _, km, _)] = result(tmp_path, rows)
    assert km < 13


def test_short_days_and_other_months_are_left_out(tmp_path):
    assert result(tmp_path, day(1, n=4) + day(2, "04-02")) == []


def test_loaded_file_has_what_the_readme_says(real, cfg):
    assert len(real) == 59768 and real.date.dtype == np.dtype("datetime64[D]")
    assert len(real.group(cfg["fit"])) == 21557


def test_empty_file_is_refused(tmp_path):
    import gzip

    with gzip.open(tmp_path / "x.csv.gz", "wt") as f:
        f.write("city,rider\n")
    with pytest.raises(ValueError, match="empty"):
        load(tmp_path / "x.csv.gz")


def test_rides_match_their_labels():
    from conftest import ROOT

    rides = json.loads((ROOT / "data/rides.json").read_text(encoding="utf8"))
    assert all(r["parcels"] == len(r["stops"]) for r in rides.values())
    assert rides["close"]["parcels"] > rides["spread"]["parcels"] and rides["spread"]["km"] > 2 * rides["close"]["km"]
