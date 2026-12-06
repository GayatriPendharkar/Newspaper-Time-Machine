"""ingest_date.py: download front pages for one date and save them.

Usage:
    uv run ingest_date.py 1912-04-15
    uv run ingest_date.py 1912-04-15 --limit 20
"""
import argparse
import json
from pathlib import Path

from loc_client import get_page_text, search_front_pages

PROJECT_ROOT = Path(__file__).resolve().parent
OUTPUT_DIR = PROJECT_ROOT / "data" / "raw"


def ingest(date, limit):
    print(f"Searching front pages for {date}...")
    results = search_front_pages(date)[:limit]
    print(f"Processing {len(results)} pages\n")

    pages = []
    for r in results:
        page_date, title, url = r.get("date"), r.get("title"), r.get("id")
        flag = "" if page_date == date else "   <-- date doesn't match!"
        print(f"- {page_date} | {title}{flag}")
        text = get_page_text(url)
        print(f"   {len(text):,} characters of text\n")
        pages.append({"date": page_date, "title": title, "url": url, "ocr": text})

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    out_file = OUTPUT_DIR / f"{date}.json"
    out_file.write_text(json.dumps(pages, indent=2), encoding="utf-8")
    print(f"Saved {len(pages)} pages to {out_file}")
    return pages


def main():
    parser = argparse.ArgumentParser(description="Download front pages for one date.")
    parser.add_argument("date", help="Date as YYYY-MM-DD, e.g. 1912-04-15")
    parser.add_argument("--limit", type=int, default=9, help="How many pages to process (default 9)")
    args = parser.parse_args()

    pages = ingest(args.date, args.limit)
    if pages and pages[0]["ocr"]:
        print("\nPreview of page 1:\n")
        print(pages[0]["ocr"][:500])


if __name__ == "__main__":
    main()
