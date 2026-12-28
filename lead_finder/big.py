"""Collect larger businesses that may need complex systems, ranked by signs of size.

Usage: python -m lead_finder.big
Revenue is not public for private companies, so size is only estimated from the
website and review count. Check the evidence column by hand before contacting anyone.
"""

import csv
import html
import json
import os
import re
import urllib.parse
from concurrent.futures import ThreadPoolExecutor

from . import config, places, run, signals

# signal -> (points, pattern)
SIZE_SIGNALS = {
    "ltd": (3, r'בע"מ|ח\.?פ\.?\s*:?\s*5\d{8}|\bLtd\b'),
    "staff": (4, r"(?<!משרה )(?<![\d,])(?:\d{1,2},\d{3}|\d{2,4}|עשרות|מאות)\s*(?:עובדים|עובדי|טכנאים|אנשי צוות|נהגים|מאבטחים)"),
    "fleet": (3, r"צי\s*(?:ה)?(?:רכב|משאיות|כלי)|(?:\d{2,3}|עשרות)\s*(?:משאיות|ניידות|אוטובוסים|כלי רכב)"),
    "branches": (2, r"סניפים|סניפי |מרלו\"ג|מרכז לוגיסטי"),
    "institutional": (2, r"משרד הביטחון|משרד הבטחון|עיריית|רשויות מקומיות|בתי חולים|מוסדות ציבור|לקוחות מוסדיים|חברת החשמל|מכרזים|רשתות שיווק"),
    "iso": (2, r"\bISO\b|\b9001\b"),
    "departments": (2, r'מחלקת (?:ה)?(?:שירות|מכירות|הנהלת|גבייה|פרויקטים|כספים|תפעול|לוגיסטיקה)|סמנכ"ל'),
    "hiring": (2, r"דרושים|קריירה|משרות פנויות"),
}
SUBPAGES = r"about|אודות|לקוחות|clients|מי-אנחנו|career|דרושים|פרויקט|project"


def collect() -> dict[str, dict]:
    """Return businesses keyed by place id. Wholesalers and factories are wanted here, so no type filter."""
    by_id: dict[str, dict] = {}
    have_key = bool(os.environ.get("GOOGLE_PLACES_API_KEY"))
    made_total = 0
    for city in config.BIG_CITIES:
        for cat, phrase in config.BIG_CATEGORIES.items():
            query = f"{phrase} {city}"
            path = places.cache_path(run.CACHE_DIR, query)
            if places.is_fresh(path, config.CACHE_DAYS) or not have_key or made_total >= config.BIG_MAX_REQUESTS:
                results = json.loads(path.read_text())["places"] if path.exists() else []
            else:
                try:
                    results, made = places.search_cached(query, run.CACHE_DIR, config.CACHE_DAYS)
                except places.QuotaExhausted:
                    print("Quota reached; run again later for the rest.")
                    have_key = False
                    continue
                made_total += made
            for p in results:
                if p.get("businessStatus", "OPERATIONAL") != "OPERATIONAL":
                    continue
                b = by_id.setdefault(p["id"], {"place": p, "categories": set(), "cities": set()})
                b["categories"].add(cat)
                b["cities"].add(city)
    print(f"Google requests this run: {made_total}")
    return by_id


def page_text(page: str) -> str:
    page = re.sub(r"(?s)<(script|style|noscript).*?</\1>", " ", page)
    text = html.unescape(re.sub(r"<[^>]+>", " ", page))
    return re.sub(r"\s+", " ", text).replace("״", '"').replace("''", '"')


def site_text(url: str) -> str:
    """Text of the home page and up to three about/clients/careers pages."""
    home = signals.fetch_html(url)
    if home is None:
        return ""
    host = urllib.parse.urlparse(url).netloc.removeprefix("www.")
    links = []
    for href in re.findall(r"""href=["']([^"'#]+)""", home):
        try:
            full = urllib.parse.urljoin(url, html.unescape(href))
            same = urllib.parse.urlparse(full).netloc.removeprefix("www.") == host
        except ValueError:
            continue
        if same and re.search(SUBPAGES, urllib.parse.unquote(full), re.I) and full not in links:
            links.append(full)
    pages = [home] + [signals.fetch_html(urllib.parse.quote(u, safe=":/?&=%")) or "" for u in links[:3]]
    return " ".join(page_text(p) for p in pages)


def size_signals(text: str, name: str, reviews: int) -> tuple[int, dict[str, str]]:
    """Return (points, signal -> the text around the match)."""
    text = f"{name.replace('״', chr(34))} | {text}"
    points = 2 if reviews >= 100 else 1 if reviews >= 30 else 0
    evidence = {}
    for key, (pts, rx) in SIZE_SIGNALS.items():
        m = re.search(rx, text)
        if m:
            points += pts
            evidence[key] = text[max(0, m.start() - 30):m.end() + 30].strip()
    return points, evidence


def main() -> None:
    businesses = list(collect().items())
    urls = {b["place"]["websiteUri"] for _, b in businesses if b["place"].get("websiteUri")}
    with ThreadPoolExecutor(24) as pool:
        texts = dict(zip(urls, pool.map(site_text, urls)))
    rows = []
    for pid, b in businesses:
        p = b["place"]
        url = p.get("websiteUri", "")
        name = p.get("displayName", {}).get("text", "")
        points, evidence = size_signals(texts.get(url, ""), name, p.get("userRatingCount", 0))
        rows.append({
            "size_score": points,
            "name": name,
            "categories": ",".join(sorted(b["categories"])),
            "cities": ",".join(sorted(b["cities"])),
            "phone": p.get("nationalPhoneNumber", ""),
            "website": url,
            "reviews": p.get("userRatingCount", 0),
            "type": (p.get("primaryTypeDisplayName") or {}).get("text", ""),
            "address": p.get("formattedAddress", ""),
            "evidence": " || ".join(f"{k}: {v}" for k, v in evidence.items()),
            "site_read": bool(texts.get(url)),
            "place_id": pid,
        })
    rows.sort(key=lambda r: -r["size_score"])
    if not rows:
        raise SystemExit("No businesses collected.")
    run.OUT_DIR.mkdir(exist_ok=True)
    with open(run.OUT_DIR / "big_leads.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"{len(rows)} businesses -> output/big_leads.csv")


if __name__ == "__main__":
    main()
