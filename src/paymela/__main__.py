"""Commands: extract, study, compare, rider, report."""

import argparse
import json
import logging
import sys
from pathlib import Path

import yaml

from . import charts, reports, site
from .checks import require, run_checks
from .days import load
from .study import fit, judge, study

log = logging.getLogger("mela")


def settings(path: Path) -> dict:
    cfg = yaml.safe_load(path.read_text(encoding="utf8"))
    cfg["data"] = path.parent / cfg["data"]
    return cfg


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="mela", description="Compare ways to pay delivery riders at the same total cost")
    p.add_argument("--config", type=Path, default=Path("config.yml"))
    sub = p.add_subparsers(dest="command", required=True)
    e = sub.add_parser("extract", help="rebuild the rider days from the published courier files")
    e.add_argument("folder", type=Path)
    c = sub.add_parser("compare", help="print how each plan does on a group of days")
    c.add_argument("group", choices=["later", "other_city"], nargs="?", default="later")
    r = sub.add_parser("rider", help="what one rider would earn under each plan")
    r.add_argument("number", type=int)
    sub.add_parser("study", help="fit the plans and run every test")
    sub.add_parser("report", help="workbook, charts and the page")
    a = p.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    try:
        cfg = settings(a.config)
        root = a.config.resolve().parent
        if a.command == "extract":
            from .extract import extract

            log.info("%d rider days written to %s", extract(a.folder, cfg["data"]), cfg["data"])
            return 0
        d = load(cfg["data"])
        require(d)
        if a.command == "compare":
            f = fit(d, cfg)
            print(f"{'plan':24s}{'Rs/parcel':>10s}{'hard days':>11s}{'cost':>8s}{'strong riders':>15s}")
            for plan in f["plans"].values():
                j = judge(plan, f["plans"]["flat"], d.group(cfg["tests"][a.group]), f["line"], cfg)
                print(f"{plan.name:24s}{plan.per_parcel:>10.2f}{j['hard_days']:>11.1%}{j['cost']:>+8.1%}{j['strong_riders']:>+15.1%}")
        elif a.command == "rider":
            for row in reports.rider_rows(d.pick(d.rider == a.number), fit(d, cfg), cfg, least_days=1):
                print("\n".join(f"{k.replace('_', ' '):24s}{v}" for k, v in row.items()))
        elif a.command == "study":
            out = study(d, cfg)
            (root / "reports/results.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf8", newline="\n")
            log.info("%.0f%% fewer hard days in the later months", out["fewer_hard_days"]["later"] * 100)
        elif a.command == "report":
            result = json.loads((root / "reports/results.json").read_text(encoding="utf8"))
            for name, ok in run_checks(d):
                log.info("check: %s: %s", name, "ok" if ok else "FAILED")
            f = fit(d, cfg)
            reports.pack(d, f, result, cfg, root / "reports/pay_plan_pack.xlsx")
            charts.plans(result, root / "assets/plans.png")
            charts.trade(result, root / "assets/trade.png")
            rides = json.loads((root / "data/rides.json").read_text(encoding="utf8"))
            site.build(site.page_data(d, f, result, rides, cfg), root / "docs/index.html")
            log.info("workbook, charts and page written")
    except (FileNotFoundError, ValueError, KeyError) as err:
        log.error("%s", err)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
