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
    "Accept-Language": "en-GB,en;q=0.9",
}


def _parse_sold_prices(soup: BeautifulSoup) -> list[float]:
    prices = []
    for item in soup.find_all("li", class_="s-item"):
        if "s-item--placeholder" in (item.get("class") or []):
            continue
        price_span = item.find("span", class_="s-item__price")
        if not price_span:
            continue
        text = price_span.get_text(strip=True)
        if " to " in text:
            continue
        text = text.replace("£", "").replace(",", "").strip()
        try:
            prices.append(float(text))
        except ValueError:
            continue
    return prices[:10]


def scrape_sold_prices(query: str) -> dict | None:
    url = f"{_BASE}?_nkw={quote(query)}&LH_Sold=1&LH_Complete=1&_sop=13"
    try:
        r = requests.get(url, headers=_HEADERS, timeout=15)
        r.raise_for_status()
    except Exception as e:
        print(f"[EBAY FETCH ERROR] {e}")
        return None
    prices = _parse_sold_prices(BeautifulSoup(r.text, "html.parser"))
    if not prices:
        return None
    return {"avg_sold_price": round(sum(prices) / len(prices), 2), "sample_count": len(prices)}
