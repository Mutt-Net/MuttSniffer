from bs4 import BeautifulSoup
from backend.scrapers.ebay import _parse_sold_prices


def _price_span(price_str, extra_class=""):
    classes = f"su-styled-text positive bold large-1 s-card__price {extra_class}".strip()
    return f'<span class="{classes}">{price_str}</span>'


MOCK_EBAY_HTML = f"""
<html><body>
  <li class="s-card s-card--horizontal">{_price_span("£25.00")}</li>
  <li class="s-card s-card--horizontal">{_price_span("£30.50")}</li>
  <li class="s-card s-card--horizontal">{_price_span("£15.00 to £25.00")}</li>
  <li class="s-card s-card--horizontal">{_price_span("£20.00")}</li>
  <li class="s-card s-card--horizontal">{_price_span("£39.95", "strikethrough")}</li>
  <li class="s-card s-card--horizontal">{_price_span("$50.00")}</li>
</body></html>
"""


def test_parse_extracts_single_gbp_prices():
    soup = BeautifulSoup(MOCK_EBAY_HTML, "html.parser")
    prices = _parse_sold_prices(soup)
    assert prices == [25.0, 30.5, 20.0]


def test_parse_skips_ranges():
    soup = BeautifulSoup(MOCK_EBAY_HTML, "html.parser")
    assert 15.0 not in _parse_sold_prices(soup)


def test_parse_skips_strikethrough():
    soup = BeautifulSoup(MOCK_EBAY_HTML, "html.parser")
    assert 39.95 not in _parse_sold_prices(soup)


def test_parse_skips_non_gbp():
    soup = BeautifulSoup(MOCK_EBAY_HTML, "html.parser")
    assert 50.0 not in _parse_sold_prices(soup)


def test_parse_caps_at_ten():
    spans = "\n".join(_price_span(f"£{i}.00") for i in range(1, 20))
    soup = BeautifulSoup(f"<html><body>{spans}</body></html>", "html.parser")
    assert len(_parse_sold_prices(soup)) == 10
