from bs4 import BeautifulSoup
from backend.scrapers.ebay import _parse_sold_prices

MOCK_EBAY_HTML = """
<ul class="srp-results">
  <li class="s-item s-item--placeholder"></li>
  <li class="s-item"><span class="s-item__price">£25.00</span></li>
  <li class="s-item"><span class="s-item__price">£30.50</span></li>
  <li class="s-item"><span class="s-item__price">£15.00 to £25.00</span></li>
  <li class="s-item"><span class="s-item__price">£20.00</span></li>
</ul>
"""


def test_parse_extracts_single_prices():
    soup = BeautifulSoup(MOCK_EBAY_HTML, "html.parser")
    prices = _parse_sold_prices(soup)
    assert prices == [25.0, 30.5, 20.0]


def test_parse_skips_ranges():
    soup = BeautifulSoup(MOCK_EBAY_HTML, "html.parser")
    prices = _parse_sold_prices(soup)
    assert 15.0 not in prices


def test_parse_skips_placeholder():
    soup = BeautifulSoup(MOCK_EBAY_HTML, "html.parser")
    assert len(_parse_sold_prices(soup)) == 3


def test_parse_caps_at_ten():
    items = "\n".join(
        f'<li class="s-item"><span class="s-item__price">£{i}.00</span></li>'
        for i in range(1, 20)
    )
    soup = BeautifulSoup(f'<ul class="srp-results">{items}</ul>', "html.parser")
    assert len(_parse_sold_prices(soup)) == 10
