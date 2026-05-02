import requests
from urllib.parse import quote
from bs4 import BeautifulSoup

_BASE = "https://www.ebay.co.uk/sch/i.html"

_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
    "Accept-Language": "en-GB,en;q=0.9",
}

_session: requests.Session | None = None


def _get_session() -> requests.Session:
    global _session
    if _session is None:
        _session = requests.Session()
        _session.headers.update(_HEADERS)
        try:
            _session.get("https://www.ebay.co.uk/", timeout=15)
        except Exception:
            pass
    return _session


def _parse_sold_prices(soup: BeautifulSoup) -> list[float]:
    prices = []
    for span in soup.find_all("span", class_="s-card__price"):
        classes = span.get("class") or []
        if "strikethrough" in classes:
            continue
        text = span.get_text(strip=True)
        if "£" not in text or " to " in text:
            continue
        text = text.replace("£", "").replace(",", "").strip()
        try:
            prices.append(float(text))
        except ValueError:
            continue
        if len(prices) >= 10:
            break
    return prices


def scrape_sold_prices(query: str) -> dict | None:
    url = f"{_BASE}?_nkw={quote(query)}&LH_Sold=1&LH_Complete=1&_sop=13"
    session = _get_session()
    try:
        r = session.get(url, headers={"Referer": "https://www.ebay.co.uk/"}, timeout=15)
        r.raise_for_status()
    except Exception as e:
        print(f"[EBAY FETCH ERROR] {e}")
        return None
    prices = _parse_sold_prices(BeautifulSoup(r.text, "html.parser"))
    if not prices:
        return None
    return {"avg_sold_price": round(sum(prices) / len(prices), 2), "sample_count": len(prices)}
