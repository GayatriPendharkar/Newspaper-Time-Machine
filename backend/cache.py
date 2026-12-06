"""cache.py: download any URL once, then reuse the saved copy.

This file knows nothing about the Library of Congress. It only knows how to:
  1. turn a URL + params into a filename,
  2. return the saved file if it exists,
  3. otherwise download it (politely, retrying on 429) and save it.

Later you can reuse it for other APIs too.
"""
import hashlib
import json
import time
from pathlib import Path

import httpx

# Build paths from this file's location, so the cache is always in the same
# place no matter where you run from (terminal, notebook in notebooks/, etc.).
PROJECT_ROOT = Path(__file__).resolve().parent
CACHE_DIR = PROJECT_ROOT / "data" / "cache"


def cache_path(url, params=None):
    """Turn a URL + its params into a safe, unique filename."""
    key = url + json.dumps(params or {}, sort_keys=True)
    return CACHE_DIR / (hashlib.md5(key.encode()).hexdigest() + ".txt")


def fetch(url, params=None, pause=1.0, max_retries=3):
    """GET a URL. Use the disk cache if we've fetched it before; retry on 429.

    pause: seconds to wait before a real request. The caller decides this,
    because only the caller knows the API's rate limit.
    """
    path = cache_path(url, params)
    if path.exists():
        print(f"   cache hit:   {url[:70]}")
        return path.read_text(encoding="utf-8")

    wait = 30
    for attempt in range(1, max_retries + 1):
        time.sleep(pause)  # stay under the rate limit
        print(f"   calling API: {url[:70]}")
        response = httpx.get(url, params=params, timeout=30, follow_redirects=True)

        if response.status_code == 429:  # too many requests: back off
            print(f"   429 received, waiting {wait}s (try {attempt}/{max_retries})")
            time.sleep(wait)
            wait *= 2  # 30s, 60s, 120s...
            continue

        response.raise_for_status()  # any other error: stop loudly
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        path.write_text(response.text, encoding="utf-8")
        return response.text

    raise RuntimeError("Still rate-limited. You're probably blocked: wait an hour.")


def fetch_json(url, params=None, pause=1.0):
    """Fetch and parse JSON.

    If the server sent HTML instead (for example a CAPTCHA page when you're
    throttled), delete that cached file so it doesn't break every later run.
    """
    text = fetch(url, params, pause=pause)
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        cache_path(url, params).unlink(missing_ok=True)
        raise RuntimeError(f"Expected JSON from {url}, got something else:\n{text[:300]}")
