"""Load a Google Ads search terms report (CSV/TSV export) into plain rows."""

from __future__ import annotations

import csv
import io
from dataclasses import dataclass
from pathlib import Path

# Column aliases: Google Ads exports headers in the account's UI language.
ALIASES = {
    "term": ["search term", "пошуковий запит", "поисковый запрос", "suchbegriff", "término de búsqueda"],
    "campaign": ["campaign", "кампанія", "кампания", "kampagne", "campaña"],
    "ad_group": ["ad group", "група оголошень", "группа объявлений", "anzeigengruppe", "grupo de anuncios"],
    "cost": ["cost", "вартість", "стоимость", "расходы", "kosten", "coste"],
    "clicks": ["clicks", "кліки", "клики", "klicks", "clics"],
    "impressions": ["impr.", "impressions", "покази", "показы", "impr", "impressionen", "impresiones"],
    "conversions": ["conversions", "конверсії", "конверсии", "conversions (all)", "konversionen", "conversiones"],
}

REQUIRED = ("term", "cost", "conversions")


@dataclass
class Row:
    term: str
    campaign: str
    ad_group: str
    cost: float
    clicks: float
    impressions: float
    conversions: float


def parse_number(value: str) -> float:
    """Parse numbers like '1,234.56', '1 234,56', '12%', '--'."""
    s = (value or "").strip().replace(" ", "").replace(" ", "")
    for sym in ("$", "€", "₴", "£", "%", "UAH", "USD", "EUR"):
        s = s.replace(sym, "")
    if s in ("", "--", "-"):
        return 0.0
    if "," in s and "." in s:
        # whichever comes last is the decimal separator
        if s.rfind(",") > s.rfind("."):
            s = s.replace(".", "").replace(",", ".")
        else:
            s = s.replace(",", "")
    elif "," in s:
        head, _, tail = s.rpartition(",")
        s = s.replace(",", "") if len(tail) == 3 and head else s.replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return 0.0


def _decode(raw: bytes) -> str:
    for enc in ("utf-8-sig", "utf-16"):
        try:
            text = raw.decode(enc)
            if "\x00" not in text:
                return text
        except UnicodeDecodeError:
            continue
    return raw.decode("latin-1")


def _match_columns(header: list[str]) -> dict[str, int] | None:
    norm = [h.strip().lower() for h in header]
    found: dict[str, int] = {}
    for key, names in ALIASES.items():
        for i, h in enumerate(norm):
            if h in names:
                found[key] = i
                break
    return found if all(k in found for k in REQUIRED) else None


def load_report(path: str | Path) -> list[Row]:
    text = _decode(Path(path).read_bytes())
    sample = text[:4096]
    delimiter = "\t" if sample.count("\t") > sample.count(",") else ","
    if delimiter == "," and sample.count(";") > sample.count(","):
        delimiter = ";"
    lines = list(csv.reader(io.StringIO(text), delimiter=delimiter))

    # Google Ads puts a title and date range above the real header; find it.
    cols = None
    start = 0
    for i, line in enumerate(lines[:30]):
        cols = _match_columns(line)
        if cols:
            start = i + 1
            break
    if not cols:
        raise ValueError(
            "Could not find the header row. Need at least: Search term, Cost, Conversions."
        )

    def get(line: list[str], key: str) -> str:
        idx = cols.get(key)
        return line[idx] if idx is not None and idx < len(line) else ""

    rows = []
    for line in lines[start:]:
        term = get(line, "term").strip()
        # Skip blank lines and the "Total: ..." summary rows at the bottom.
        if not term or term.lower().startswith(("total", "усього", "итого", "всего")):
            continue
        rows.append(
            Row(
                term=term.lower(),
                campaign=get(line, "campaign").strip(),
                ad_group=get(line, "ad_group").strip(),
                cost=parse_number(get(line, "cost")),
                clicks=parse_number(get(line, "clicks")),
                impressions=parse_number(get(line, "impressions")),
                conversions=parse_number(get(line, "conversions")),
            )
        )
    return rows
