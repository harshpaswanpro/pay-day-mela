"""Turn the published courier files (LaDe-D, parquet) into one row per rider and working day."""

import gzip
import json
import math
from pathlib import Path

import duckdb
import numpy as np

CITIES = ("cq", "yt")
FAR = 30  # km: a longer jump between two stops is a GPS fault, not a ride
KM = "2*6371*asin(sqrt(pow(sin(radians({b}-{a})/2),2) + cos(radians({b}))*cos(radians({a}))*pow(sin(radians({d}-{c})/2),2)))"


def tables(con: duckdb.DuckDBPyConnection, path: Path) -> None:
    """`stops` has every delivery in the order it happened, `days` one row per rider and day."""
    con.execute(
        f"""create or replace table stops as
        with t as (select city, courier_id rider, order_id, strptime('2022-'||accept_time,'%Y-%m-%d %H:%M:%S') took,
                strptime('2022-'||delivery_time,'%Y-%m-%d %H:%M:%S') done, delivery_gps_lng x, delivery_gps_lat y, accept_gps_lng ax, accept_gps_lat ay
            from read_parquet(?) where delivery_gps_lat > 1 and delivery_time >= accept_time),
        u as (select *, done::date as day, lag(x) over w px, lag(y) over w py from t window w as (partition by rider, done::date order by done, order_id))
        select *, {KM.format(a="py", b="y", c="px", d="x")} leg from u""",
        [str(path)],
    )
    con.execute(
        f"""create or replace table days as
        with a as (select city, rider, day, count(*) parcels, sum(case when leg <= {FAR} then leg else 0 end) between_stops,
                median(ax) filter (where ay > 1) hx, median(ay) filter (where ay > 1) hy,
                arg_min(x, (done, order_id)) fx, arg_min(y, (done, order_id)) fy, arg_max(x, (done, order_id)) lx, arg_max(y, (done, order_id)) ly,
                date_diff('minute', least(min(done), coalesce(min(took) filter (where took::date = day), min(done))), max(done)) / 60.0 as hours
            from stops group by all),
        b as (select *, coalesce({KM.format(a="hy", b="fy", c="hx", d="fx")}, 0) out_leg, coalesce({KM.format(a="hy", b="ly", c="hx", d="lx")}, 0) back_leg from a)
        select city, rider, day, parcels, between_stops + least(out_leg, {FAR}) + least(back_leg, {FAR}) km, hours, hx, hy
        from b where parcels >= 5 and hours >= 4 and month(day) between 5 and 10""",
    )


def ride(con: duckdb.DuckDBPyConnection, rider: int, day) -> dict:
    """One real day as metres from the hub, turned by a fixed angle so it cannot be placed on a map."""
    hx, hy, km, hours, parcels = con.execute("select hx, hy, km, hours, parcels from days where rider = ? and day = ?", [rider, day]).fetchone()
    rows = con.execute("select x, y, hour(done) * 60 + minute(done) from stops where rider = ? and day = ? order by done, order_id", [rider, day]).fetchall()
    c, s = math.cos(1.1), math.sin(1.1)
    pts = [((x - hx) * 111320 * math.cos(math.radians(hy)), (y - hy) * 110540) for x, y, _ in rows]
    return {
        "parcels": parcels,
        "km": round(km, 2),
        "hours": round(hours, 2),
        "stops": [[round(c * a - s * b, -1), round(s * a + c * b, -1), m] for (a, b), (_, _, m) in zip(pts, rows, strict=True)],
    }


def pick_rides(con: duckdb.DuckDBPyConnection) -> dict:
    """Three days for the ride: a close-packed one, a spread-out one and a quiet one, each typical of its kind."""
    want = {
        "close": "parcels between 18 and 26 and km between 4 and 10 and hours between 8 and 13",
        "spread": "parcels between 12 and 20 and km between 25 and 45 and hours between 8 and 13",
        "quiet": "parcels between 6 and 9 and km between 8 and 16 and hours between 8 and 13",
    }
    clean = "not exists (select 1 from stops s where s.rider = d.rider and s.day = d.day and s.leg > 9)"
    out = {}
    for name, rule in want.items():
        rider, day = con.execute(
            f"select rider, day from days d where month(day) >= 8 and {rule} and {clean} order by (rider * 37 + dayofyear(day)) % 101, rider, day limit 1"
        ).fetchone()
        out[name] = ride(con, rider, day)
    return out


def extract(folder: Path, target: Path) -> int:
    con = duckdb.connect()
    lines, first = ["city,rider,date,parcels,km,hours"], 1
    for key in CITIES:
        tables(con, folder / f"delivery_{key}.parquet")
        rows = con.execute("select city, rider, day, parcels, round(km, 2), round(hours, 2) from days order by rider, day").fetchall()
        number = {r: first + i for i, r in enumerate(np.unique([r[1] for r in rows]).tolist())}  # new numbers, not the published ones
        first += len(number)
        lines += [f"{c},{number[r]},{d},{n},{km},{h}" for c, r, d, n, km, h in rows]
        if key == "cq":
            (target.parent / "rides.json").write_text(json.dumps(pick_rides(con), separators=(",", ":")) + "\n", encoding="utf8", newline="\n")
    with gzip.GzipFile(target, "wb", mtime=0) as raw:
        raw.write(("\n".join(lines) + "\n").encode())
    return len(lines) - 1
