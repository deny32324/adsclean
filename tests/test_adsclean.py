import csv
from pathlib import Path

from adsclean.analyze import aggregate_terms, wasted_ngrams, wasted_terms
from adsclean.cli import main
from adsclean.report import load_report, parse_number

REPORT = """Search terms report
"December 1, 2026 - December 31, 2026"
Search term,Campaign,Ad group,Clicks,Impr.,Cost,Conversions
dentist kyiv,Dental,Main,10,100,"1,200.50",3
free dentist kyiv,Dental,Main,8,90,40.00,0
dentist jobs,Dental,Main,5,60,25.00,0
dental jobs kyiv,Dental,Main,4,50,20.00,0
dentist near me,Dental,Main,3,30,2.00,0
Total: Account,,,30,330,"1,287.50",3
"""


def write(tmp_path: Path, text: str, name="r.csv") -> Path:
    p = tmp_path / name
    p.write_text(text, encoding="utf-8")
    return p


def test_parse_number():
    assert parse_number("1,200.50") == 1200.5
    assert parse_number("1 200,50") == 1200.5
    assert parse_number("12,5") == 12.5
    assert parse_number("1,234") == 1234
    assert parse_number("--") == 0
    assert parse_number("₴ 40") == 40


def test_load_skips_title_and_total(tmp_path):
    rows = load_report(write(tmp_path, REPORT))
    assert len(rows) == 5
    assert rows[0].cost == 1200.5


def test_ukrainian_semicolon_report(tmp_path):
    text = "Пошуковий запит;Кампанія;Вартість;Конверсії\nкупити двері;Двері;15,50;0\n"
    rows = load_report(write(tmp_path, text))
    assert rows[0].term == "купити двері" and rows[0].cost == 15.5


def test_wasted_terms_and_protection(tmp_path):
    stats = aggregate_terms(load_report(write(tmp_path, REPORT)))
    terms = [t.term for t in wasted_terms(stats, min_cost=5)]
    assert terms == ["free dentist kyiv", "dentist jobs", "dental jobs kyiv"]

    grams = [g.ngram for g in wasted_ngrams(stats, min_cost=10)]
    assert "jobs" in grams
    # "dentist" and "kyiv" appear in a converting term, so never suggested
    assert "dentist" not in grams and "kyiv" not in grams


def test_cli_writes_editor_csv(tmp_path, capsys):
    out = tmp_path / "neg.csv"
    assert main([str(write(tmp_path, REPORT)), "--min-cost", "5", "-o", str(out)]) == 0
    rows = list(csv.reader(out.open(encoding="utf-8")))
    assert rows[0] == ["Campaign", "Keyword", "Criterion Type"]
    assert ["Dental", "dentist jobs", "Negative exact"] in rows


def test_missing_columns(tmp_path, capsys):
    assert main([str(write(tmp_path, "a,b\n1,2\n"))]) == 2
