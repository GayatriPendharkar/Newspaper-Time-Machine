"""loc_client.py: everything specific to the Library of Congress API.

Two kinds of requests:
  - main API (www.loc.gov): search + page records, about 20 requests/min
  - microservices (tile.loc.gov): the actual page text, about 150 requests/min
"""
import json

from cache import fetch, fetch_json

SEARCH_URL = "https://www.loc.gov/collections/chronicling-america/"
SEARCH_PAGE_SIZE = 80  # results per search request (API allows 20, 40, 80, 160)
MAX_SEARCH_PAGES = 5   # safety limit so a bug can't loop forever

PAUSE_API = 3.5        # seconds before a main-API request (20/min limit)
PAUSE_SERVICE = 0.5    # seconds before a microservice request (150/min limit)


def search_front_pages(date):
    """Return every front page the archive has for `date` (YYYY-MM-DD).

    Follows the `next` link in `pagination` until there are no more results.
    """
    params = {
        "dl": "page",
        "start_date": date,
        "end_date": date,
        "searchType": "advanced",
        "front_pages_only": "true",
        "fo": "json",
        "c": SEARCH_PAGE_SIZE,
    }
    data = fetch_json(SEARCH_URL, params, pause=PAUSE_API)
    print(f" Total front pages for {date}: {data['pagination']['of']}")
    results = data["results"]

    # Pagination: the `next` URL already contains every parameter.
    next_url = data["pagination"].get("next")
    pages_fetched = 1
    while next_url and pages_fetched < MAX_SEARCH_PAGES:
        data = fetch_json(next_url, pause=PAUSE_API)
        results.extend(data["results"])
        next_url = data["pagination"].get("next")
        pages_fetched += 1

    return results


def extract_full_text(raw):
    """The text service may return JSON or plain text. Handle both."""
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        return raw  # it was plain text
    if isinstance(data, dict):
        if data.get("full_text"):
            return data["full_text"]
        for value in data.values():  # sometimes nested one level
            if isinstance(value, dict) and value.get("full_text"):
                return value["full_text"]
    return ""


def get_page_text(page_url):
    """Page record from the main API, then the words from the text microservice."""
    record = fetch_json(page_url, {"fo": "json"}, pause=PAUSE_API)
    service_url = record.get("fulltext_service")
    if service_url:
        return extract_full_text(fetch(service_url, pause=PAUSE_SERVICE))
    return ""
