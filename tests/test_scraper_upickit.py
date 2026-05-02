from bs4 import BeautifulSoup
from backend.scrapers.upickit import _parse_cars

MOCK_HTML = """
<html><body>
<a href="/A123456"><h5>2018 VOLKSWAGEN GOLF 1.6 TDI</h5><p>Manual Diesel Fresh!</p></a>
<a href="/C789012"><h5>2015 AUDI A3 1.4 TFSI</h5><p>Manual Petrol</p></a>
<a href="/A999999"><h5>2010 FORD FOCUS 1.6</h5><p>Manual Petrol</p></a>
<a href="/about">About us</a>
</body></html>
"""


def test_parse_cars_filters_vag():
    soup = BeautifulSoup(MOCK_HTML, "html.parser")
    assert len(_parse_cars(soup)) == 2


def test_parse_cars_car_id():
    soup = BeautifulSoup(MOCK_HTML, "html.parser")
    cars = _parse_cars(soup)
    assert cars[0]['car_id'] == 'A123456'


def test_parse_cars_fresh_flag():
    soup = BeautifulSoup(MOCK_HTML, "html.parser")
    cars = _parse_cars(soup)
    golf = next(c for c in cars if 'GOLF' in c['title'])
    a3 = next(c for c in cars if 'A3' in c['title'])
    assert golf['fresh'] is True
    assert a3['fresh'] is False


def test_parse_cars_deduplicates():
    html = """<html><body>
    <a href="/A111"><h5>VOLKSWAGEN GOLF</h5></a>
    <a href="/A111"><h5>VOLKSWAGEN GOLF</h5></a>
    </body></html>"""
    soup = BeautifulSoup(html, "html.parser")
    assert len(_parse_cars(soup)) == 1
