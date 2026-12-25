import json

import pytest
from conftest import ROOT
from openpyxl import load_workbook

from paymela import reports, site
from paymela.__main__ import main
from paymela.study import study


@pytest.fixture(scope="session")
def saved():
    return json.loads((ROOT / "reports/results.json").read_text(encoding="utf8"))


def test_published_results_can_be_repeated(real, cfg, saved):
    again = study(real, cfg)
    for group, plans in saved["groups"].items():
        for name, row in plans.items():
            for key, value in row.items():
                assert again["groups"][group][name][key] == pytest.approx(value, abs=0.002 if isinstance(value, float) else 1), (group, name, key)
    assert again["range"]["later"] == pytest.approx(saved["range"]["later"], abs=0.01)
    assert again["rent"]["weeks"] == saved["rent"]["weeks"]


def test_headline_follows_from_the_table(saved):
    g = saved["groups"]["later"]
    assert saved["fewer_hard_days"]["later"] == pytest.approx(1 - g["chosen"]["hard_days"] / g["flat"]["hard_days"], abs=0.001)


def test_workbook_has_live_formulas(real, fitted, saved, cfg, tmp_path):
    path = tmp_path / "pack.xlsx"
    reports.pack(real, fitted, saved, cfg, path)
    book = load_workbook(path)
    assert book.sheetnames == ["Plans", "Riders", "Try rates", "Scooter owner", "Hub visits"]
    later = real.group(cfg["tests"]["later"])
    assert book["Riders"].max_row == 4 + len(reports.rider_rows(later, fitted, cfg))
    assert book["Try rates"]["E5"].value.startswith("=COUNTIF(F15:F414")
    assert book["Try rates"].max_row == 414


def test_page_is_complete(real, fitted, saved, cfg, tmp_path):
    rides = json.loads((ROOT / "data/rides.json").read_text(encoding="utf8"))
    data = site.page_data(real, fitted, saved, rides, cfg)
    assert len(data["jars"]["riders"]) == 10 and len(data["jars"]["dates"]) == 12
    assert [len(c) for c in data["fit"] + data["later"]] == [5000] * 8
    out = tmp_path / "index.html"
    site.build(data, out)
    page = out.read_text(encoding="utf8")
    assert "/*DATA*/" not in page and "src=" not in page


def test_commands_run(capsys):
    cfg = ["--config", str(ROOT / "config.yml")]
    assert main([*cfg, "compare", "other_city"]) == 0
    assert "Daily minimum" in capsys.readouterr().out
    assert main([*cfg, "rider", "189"]) == 0
    assert main([*cfg, "rider", "999999"]) == 1


def test_missing_settings_are_a_clear_failure(tmp_path):
    assert main(["--config", str(tmp_path / "none.yml"), "compare"]) == 1
