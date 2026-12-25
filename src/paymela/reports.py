"""The workbook an operations desk would open: plans, riders, and sheets to try other rates."""

from pathlib import Path

import numpy as np
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill

from .days import Days
from .plans import gross, take_home

INPUT = PatternFill("solid", fgColor="FFF2CC")
HEAD = PatternFill("solid", fgColor="7A2E1D")
RS, PCT, RS2 = "#,##0", "0.0%", "#,##0.00"


def rider_rows(d: Days, f: dict, cfg: dict, least_days: int | None = None) -> list[dict]:
    """One row per rider: average day under flat pay and under the chosen plan."""
    least = cfg["strong_riders"]["min_days"] if least_days is None else least_days
    if not len(d):
        raise ValueError("no days for this rider")
    who, at = np.unique(d.rider, return_inverse=True)
    n = np.bincount(at)
    flat, best = f["plans"]["flat"], f["plans"]["chosen"]

    def mean(v):
        return np.bincount(at, v) / n

    cols = {
        "rider": who,
        "days": n,
        "parcels_a_day": mean(d.parcels).round(1),
        "road_km_a_day": mean(d.km * cfg["road_factor"]).round(1),
        "pay_flat": mean(gross(flat, d, cfg)).round(),
        "pay_new": mean(gross(best, d, cfg)).round(),
        "hard_days_flat": mean(take_home(flat, d, cfg) < f["line"]).round(3),
        "hard_days_new": mean(take_home(best, d, cfg) < f["line"]).round(3),
    }
    return [dict(zip(cols, [v.item() for v in row], strict=True)) for row in zip(*cols.values(), strict=True) if row[1] >= least]


def _top(ws, title: str, note: str, head: list[str], widths: list[int]) -> None:
    ws["A1"], ws["A2"] = title, note
    ws["A1"].font, ws["A2"].font = Font(bold=True, size=14), Font(italic=True, color="555555")
    for i, h in enumerate(head, 1):
        c = ws.cell(4, i, h)
        c.font, c.fill, c.alignment = Font(bold=True, color="FFFFFF"), HEAD, Alignment(wrap_text=True, vertical="top")
    for i, w in enumerate(widths):
        ws.column_dimensions[chr(65 + i)].width = w


def _format(ws, first: int, formats: dict[str, str]) -> None:
    for col, fmt in formats.items():
        for c in ws[col][first - 1 :]:
            c.number_format = fmt


def _plans(ws, result: dict) -> None:
    head = [
        "Plan",
        "Rs per parcel",
        "Rs per km",
        "Daily minimum, Rs",
        "Hard days, later months",
        "Hard days, second city",
        "Cost against budget, later",
        "Cost against budget, second city",
        "Pay of the strongest quarter, later",
    ]
    _top(
        ws,
        "Four ways to pay, one budget",
        "Rates were set on May to July in Chongqing so that every plan costs the same. Later is August to October. The second city is Yantai.",
        head,
        [26, 12, 10, 14, 14, 14, 16, 16, 18],
    )
    for key, plan in result["plans"].items():
        a, b = result["groups"]["later"][key], result["groups"]["other_city"][key]
        ws.append([plan["name"], plan["per_parcel"], plan["per_km"], plan["guarantee"], a["hard_days"], b["hard_days"], a["cost"], b["cost"], a["strong_riders"]])
    _format(ws, 5, {"B": RS2, "C": RS2, "D": RS, "E": PCT, "F": PCT, "G": PCT, "H": PCT, "I": PCT})
    ws["A10"] = f"A hard day is one that leaves under Rs {result['hard_line']} after petrol."
    ws["A11"] = "Rupee rates are assumptions. The working days are real."


def _riders(ws, rows: list[dict]) -> None:
    head = ["Rider", "Days", "Parcels a day", "Road km a day", "Average day, flat pay", "Average day, daily minimum", "Change", "Hard days, flat pay", "Hard days, daily minimum"]
    _top(ws, "What each rider would earn", "August to October, riders with at least 20 days. Largest gain first.", head, [10, 8, 12, 12, 14, 16, 10, 12, 16])
    for i, r in enumerate(sorted(rows, key=lambda r: (r["pay_flat"] / r["pay_new"], r["rider"])), 5):
        v = list(r.values())
        ws.append([*v[:6], f"=F{i}/E{i}-1", *v[6:]])
    _format(ws, 5, {"C": "0.0", "D": "0.0", "E": RS, "F": RS, "G": PCT, "H": "0%", "I": "0%"})
    ws.freeze_panes, ws.auto_filter.ref = "A5", f"A4:I{ws.max_row}"


def _inputs(ws, rows: list[tuple], at: str = "A", val: str = "B", first: int = 5) -> None:
    for i, (name, value, fmt) in enumerate(rows, first):
        ws[f"{at}{i}"], ws[f"{val}{i}"] = name, value
        ws[f"{val}{i}"].fill, ws[f"{val}{i}"].number_format = INPUT, fmt


def _try(ws, d: Days, f: dict, cfg: dict, n: int = 400) -> None:
    """A calculator on real days, drawn at random. Yellow cells can be changed."""
    _top(
        ws,
        "Try your own rates",
        "Change the yellow cells. The numbers below them use 400 real rider days, drawn at random from the later months.",
        ["Your plan", "", "", "What it does", ""],
        [34, 14, 12, 34, 14, 12, 14, 14, 12],
    )
    best = f["plans"]["chosen"]
    _inputs(
        ws,
        [
            ("Rs per parcel", round(best.per_parcel, 2), RS2),
            ("Rs per road km", best.per_km, RS2),
            ("Daily minimum, Rs", best.guarantee, RS),
            ("Hours needed for the minimum", cfg["guarantee_hours"], "0"),
            ("Petrol, Rs per road km", cfg["petrol_per_km"], RS2),
            ("A day is hard under, Rs", round(f["line"]), RS),
            ("Flat rate to compare with, Rs per parcel", cfg["flat_rate"], RS2),
        ],
    )
    a, b = 15, 14 + n
    for i, (name, formula, fmt) in enumerate(
        [
            ("Hard days", f'=COUNTIF(F{a}:F{b},"<"&B10)/COUNT(F{a}:F{b})', PCT),
            ("Hard days with flat pay", f'=COUNTIF(H{a}:H{b},"<"&B10)/COUNT(H{a}:H{b})', PCT),
            ("Cost against flat pay", f"=SUM(E{a}:E{b})/SUM(G{a}:G{b})-1", PCT),
            ("Average pay for a day, Rs", f"=AVERAGE(E{a}:E{b})", RS),
            ("Average pay per parcel, Rs", f"=SUM(E{a}:E{b})/SUM(B{a}:B{b})", RS2),
        ],
        5,
    ):
        ws[f"D{i}"], ws[f"E{i}"] = name, formula
        ws[f"E{i}"].number_format, ws[f"E{i}"].font = fmt, Font(bold=True)
    for i, h in enumerate(["Rider and date", "Parcels", "Road km", "Hours out", "Your plan, Rs", "Left after petrol, Rs", "Flat pay, Rs", "Flat pay left after petrol, Rs"], 1):
        c = ws.cell(14, i, h)
        c.font, c.fill, c.alignment = Font(bold=True, color="FFFFFF"), HEAD, Alignment(wrap_text=True, vertical="top")
    pick = np.sort(np.random.default_rng(cfg["seed"]).choice(len(d), n, replace=False))
    for i, k in enumerate(pick, a):
        ws.append(
            [
                f"{d.rider[k]}, {d.date[k]}",
                int(d.parcels[k]),
                round(float(d.km[k]) * cfg["road_factor"], 1),
                float(d.hours[k]),
                f"=IF(D{i}>=B$8,MAX(B{i}*B$5+C{i}*B$6,B$7),B{i}*B$5+C{i}*B$6)",
                f"=E{i}-C{i}*B$9",
                f"=B{i}*B$11",
                f"=G{i}-C{i}*B$9",
            ]
        )
    _format(ws, a, {"C": "0.0", "D": "0.0", "E": RS, "F": RS, "G": RS, "H": RS})


def _owner(ws, cfg: dict) -> None:
    _top(
        ws,
        "One scooter, one month",
        "For a fleet owner. The yellow figures are examples only: type in real ones after a visit.",
        ["Your figures", "", "", "Result", ""],
        [36, 14, 6, 38, 14],
    )
    _inputs(
        ws,
        [
            ("Rent per week, Rs", cfg["vehicle"]["rent_per_week"], RS),
            ("Weeks rented out in a year", 44, "0"),
            ("Loan payment per month, Rs", 3500, RS),
            ("Upkeep, insurance and charging per month, Rs", 2200, RS),
            ("Commission on rider pay", 0.0, PCT),
            ("Rider pay per week, Rs", 4500, RS),
        ],
    )
    for i, (name, formula, fmt) in enumerate(
        [
            ("Weeks rented in a month", "=B6/12", "0.0"),
            ("Income per month, Rs", "=E5*(B5+B9*B10)", RS),
            ("Cost per month, Rs", "=B7+B8", RS),
            ("Profit per month, Rs", "=E6-E7", RS),
            ("Weeks a month needed to break even", "=E7/(B5+B9*B10)", "0.0"),
            ("Rent as a share of rider pay", "=B5/B10", "0%"),
        ],
        5,
    ):
        ws[f"D{i}"], ws[f"E{i}"] = name, formula
        ws[f"E{i}"].number_format, ws[f"E{i}"].font = fmt, Font(bold=True)


def _visit(ws) -> None:
    head = [
        "Date",
        "Hub or yard",
        "Rider or owner",
        "Orders that day",
        "Hours out",
        "Road km",
        "Pay per order, Rs",
        "Pay per km, Rs",
        "Bonus or minimum, Rs",
        "Rent per week, Rs",
        "Petrol or charging that day, Rs",
        "Left at the end of the day, Rs",
    ]
    _top(
        ws,
        "Hub visit form",
        "One line per person. The averages fill in as you type, and can replace the assumed rates in config.yml.",
        head,
        [12, 20, 16, 12, 10, 10, 12, 12, 14, 12, 16, 16],
    )
    ws["A5"] = "Average"
    for col in "DEFGHIJKL":
        ws[f"{col}5"] = f'=IF(COUNT({col}6:{col}205),AVERAGE({col}6:{col}205),"")'
        ws[f"{col}5"].number_format = "#,##0.0"
    for c in ws[5]:
        c.font = Font(bold=True)
    for row in ws["A6:L30"]:
        for c in row:
            c.fill = INPUT
    ws.freeze_panes = "A6"


def pack(all_days: Days, f: dict, result: dict, cfg: dict, path: Path) -> None:
    later = all_days.group(cfg["tests"]["later"])
    book = Workbook()
    book.active.title = "Plans"
    _plans(book.active, result)
    _riders(book.create_sheet("Riders"), rider_rows(later, f, cfg))
    _try(book.create_sheet("Try rates"), later, f, cfg)
    _owner(book.create_sheet("Scooter owner"), cfg)
    _visit(book.create_sheet("Hub visits"))
    book.save(path)
