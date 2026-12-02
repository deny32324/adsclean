# adsclean

Find wasted spend in a Google Ads **search terms report** and export negative keywords that Google Ads Editor can import.

- Reads the CSV/TSV report straight from Google Ads, including the title lines above the header and the "Total" rows below it
- Understands English, Ukrainian, Russian, German and Spanish column names, and number formats such as `1,234.56` and `1 234,56`
- Flags search terms that spent money and never converted (exact-match negatives)
- Finds words and phrases that appear only in non-converting terms (phrase-match candidates)
- **Under-cleans on purpose**: it never suggests a word that also appears in a converting search term
- No dependencies, just Python 3.10+

## Install

```bash
pip install git+https://github.com/deny32324/adsclean
```

## Usage

1. In Google Ads open **Insights and reports → Search terms**, pick a date range, then **Download → CSV**.
2. Run:

```bash
adsclean search_terms.csv --min-cost 5 --protect "brandname" -o negatives.csv
```

Example output:

```
Search terms: 1834   Total cost: 12,480.20
Non-converting terms flagged: 212   Their cost: 2,315.70 (18.6%)

Top non-converting search terms (exact-match negatives):
       40.00      8 clicks  [free dentist kyiv]
       25.00      5 clicks  [dentist jobs]

Words/phrases that only appear in non-converting terms (phrase-match candidates):
       45.00  in   2 terms  "jobs"
```

3. In Google Ads Editor choose **Account → Import → From file** and select `negatives.csv`.

## Options

| Option | Default | Meaning |
|---|---|---|
| `--min-cost` | 5 | Minimum spend of a non-converting term to flag it |
| `--min-clicks` | 1 | Minimum clicks of a non-converting term |
| `--ngram-min-cost` | 2 × min-cost | Minimum spend of a wasteful word or phrase |
| `--max-ngram` | 2 | Longest phrase to analyze (1–3 words) |
| `--protect` | | Comma-separated words never to block, e.g. your brand |
| `--level` | campaign | `campaign` or `account` negatives in the export |
| `-o` | | Path for the Google Ads Editor CSV |

Always review the list before importing. A term with no conversions in a short date range may still be worth keeping.

## Contributing

Issues and pull requests are welcome, especially column names for more languages and real anonymized report samples that the parser fails on.

```bash
pip install -e . pytest
pytest
```

## License

MIT
