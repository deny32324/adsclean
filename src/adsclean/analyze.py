"""Find wasted spend and negative keyword candidates."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field

from .report import Row


@dataclass
class TermStat:
    term: str
    campaigns: set[str] = field(default_factory=set)
    cost: float = 0.0
    clicks: float = 0.0
    conversions: float = 0.0


@dataclass
class NgramStat:
    ngram: str
    terms: int = 0
    cost: float = 0.0
    clicks: float = 0.0
    conversions: float = 0.0


def aggregate_terms(rows: list[Row]) -> dict[str, TermStat]:
    stats: dict[str, TermStat] = {}
    for r in rows:
        s = stats.setdefault(r.term, TermStat(r.term))
        if r.campaign:
            s.campaigns.add(r.campaign)
        s.cost += r.cost
        s.clicks += r.clicks
        s.conversions += r.conversions
    return stats


def wasted_terms(stats: dict[str, TermStat], min_cost: float, min_clicks: float = 0) -> list[TermStat]:
    """Search terms that spent at least min_cost and never converted."""
    out = [
        s for s in stats.values()
        if s.conversions == 0 and s.cost >= min_cost and s.clicks >= min_clicks
    ]
    return sorted(out, key=lambda s: s.cost, reverse=True)


def ngrams(words: list[str], n: int) -> set[str]:
    return {" ".join(words[i:i + n]) for i in range(len(words) - n + 1)}


def wasted_ngrams(
    stats: dict[str, TermStat],
    min_cost: float,
    min_terms: int = 2,
    max_n: int = 2,
    protect: set[str] | None = None,
) -> list[NgramStat]:
    """Words/phrases that appear across several non-converting terms.

    A word that also appears in ANY converting term is skipped:
    it is better to under-clean than to block traffic that sells.
    """
    protect = {p.lower() for p in (protect or set())}
    agg: dict[str, NgramStat] = defaultdict(lambda: NgramStat(""))
    converting: set[str] = set()

    for s in stats.values():
        words = s.term.split()
        grams = set()
        for n in range(1, max_n + 1):
            grams |= ngrams(words, n)
        if s.conversions > 0:
            converting |= grams
        for g in grams:
            a = agg[g]
            a.ngram = g
            a.terms += 1
            a.cost += s.cost
            a.clicks += s.clicks
            a.conversions += s.conversions

    out = []
    for g, a in agg.items():
        if a.conversions > 0 or g in converting:
            continue
        if any(p in g.split() or p == g for p in protect):
            continue
        if len(g) < 3 or a.terms < min_terms or a.cost < min_cost:
            continue
        out.append(a)
    return sorted(out, key=lambda a: a.cost, reverse=True)
