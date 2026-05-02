import requests
from bs4 import BeautifulSoup

BASE_URL = "https://www.upickit.co.uk"
WATCHED_MAKES = ["VOLKSWAGEN", "AUDI", "SEAT", "SKODA"]

_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-GB,en;q=0.9",
}


def _parse_cars(soup: BeautifulSoup) -> list[dict]:
    cars = []
    seen_ids: set[str] = set()
    for link in soup.find_all("a", href=True):
        href = link["href"]
        if not (href.startswith("/A") or href.startswith("/C")) or len(href) < 5:
            continue
        if "/site-map/" in href:
            continue
        car_id = href.strip("/")
        if car_id in seen_ids:
            continue
        seen_ids.add(car_id)
        title_tag = link.find("h5")
        if not title_tag:
            continue
        title = title_tag.get_text(strip=True)
        if not any(make in title.upper() for make in WATCHED_MAKES):
            continue
        details = " ".join(p.get_text(strip=True) for p in link.find_all(["p", "li"]))
        cars.append({
            "car_id": car_id,
            "title": title,
            "details": details,
            "url": f"{BASE_URL}/{car_id}",
            "fresh": "Fresh!" in link.get_text(),
        })
    return cars


def fetch_vag_cars() -> list[dict]:
    try:
        r = requests.get(BASE_URL + "/", headers=_HEADERS, timeout=15)
        r.raise_for_status()
    except Exception as e:
        print(f"[UPICKIT FETCH ERROR] {e}")
        return []
    return _parse_cars(BeautifulSoup(r.text, "html.parser"))
