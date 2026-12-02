"""Command line entry point: adsclean REPORT.csv"""

from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

from . import __version__
from .analyze import aggregate_terms, wasted_ngrams, wasted_terms
from .report import load_report


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="adsclean",
        description="Find wasted spend in a Google Ads search terms report and "
        "export negative keywords ready for Google Ads Editor.",
    )
    p.add_argument("report", help="Search terms report exported from Google Ads (CSV or TSV)")
    p.add_argument("--min-cost", type=float, default=5.0,
                   help="Minimum spend of a non-converting search term to flag it (default: 5)")
    p.add_argument("--min-clicks", type=float, default=1,
                   help="Minimum clicks of a non-converting search term (default: 1)")
    p.add_argument("--ngram-min-cost", type=float, default=None,
                   help="Minimum spend of a wasteful word/phrase (default: 2 x --min-cost)")
    p.add_argument("--max-ngram", type=int, default=2, choices=(1, 2, 3),
                   help="Longest phrase to analyze, in words (default: 2)")
    p.add_argument("--protect", default="",
                   help="Comma-separated words never to suggest as negatives, e.g. brand names")
    p.add_argument("-o", "--output", default=None,
                   help="Write negatives as a Google Ads Editor CSV to this path")
    p.add_argument("--level", choices=("campaign", "account"), default="campaign",
                   help="Add negatives per campaign or as one account-level list (default: campaign)")
    p.add_argument("--top", type=int, default=20, help="Rows to print per section (default: 20)")
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        rows = load_report(args.report)
    except (OSError, ValueError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2

    stats = aggregate_terms(rows)
    total_cost = sum(s.cost for s in stats.values())
    terms = wasted_terms(stats, args.min_cost, args.min_clicks)
    protect = {w.strip() for w in args.protect.split(",") if w.strip()}
    ngram_min = args.ngram_min_cost if args.ngram_min_cost is not None else args.min_cost * 2
    grams = wasted_ngrams(stats, ngram_min, max_n=args.max_ngram, protect=protect)
    # Protected words also shield whole search terms.
    terms = [t for t in terms if not any(p.lower() in t.term.split() for p in protect)]

    waste = sum(t.cost for t in terms)
    share = (waste / total_cost * 100) if total_cost else 0
    print(f"Search terms: {len(stats)}   Total cost: {total_cost:,.2f}")
    print(f"Non-converting terms flagged: {len(terms)}   Their cost: {waste:,.2f} ({share:.1f}%)\n")

    print("Top non-converting search terms (exact-match negatives):")
    for t in terms[: args.top]:
        print(f"  {t.cost:>10,.2f}  {int(t.clicks):>5} clicks  [{t.term}]")
    print("\nWords/phrases that only appear in non-converting terms (phrase-match candidates):")
    for g in grams[: args.top]:
        print(f'  {g.cost:>10,.2f}  in {g.terms:>3} terms  "{g.ngram}"')
    print("\nReview phrase candidates by hand before adding them.")

    if args.output:
        write_editor_csv(Path(args.output), terms, args.level)
        print(f"\nSaved {len(terms)} exact negatives to {args.output}")
    return 0


def write_editor_csv(path: Path, terms, level: str) -> None:
    """CSV that Google Ads Editor accepts via Account > Import > From file."""
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if level == "account":
            w.writerow(["Keyword", "Criterion Type"])
            for t in terms:
                w.writerow([t.term, "Negative exact"])
        else:
            w.writerow(["Campaign", "Keyword", "Criterion Type"])
            for t in terms:
                for c in sorted(t.campaigns) or [""]:
                    w.writerow([c, t.term, "Negative exact"])


if __name__ == "__main__":
    raise SystemExit(main())
