from bs4 import BeautifulSoup
from backend.scrapers.upickit import _parse_cars


def _card(car_id, title, year, details, fresh=False):
    fresh_li = "<li>Fresh!</li>" if fresh else ""
    return f"""
<div class="card">
  <div class="card__content">
    <div class="card__head">
      <h5><a class="ajax" href="{car_id}">{title} <small>{year}</small></a></h5>
    </div>
    <div class="card__body"><p>{details}</p></div>
    <div class="card__footer"><ul>{fresh_li}</ul></div>
  </div>
</div>"""


MOCK_HTML = f"""<html><body>
{_card('A123456', 'VOLKSWAGEN GOLF', '2018', '1.6L DIESEL', fresh=True)}
{_card('C789012', 'AUDI A3', '2015', '1.4L PETROL')}
{_card('A999999', 'FORD FOCUS', '2010', '1.6L PETROL')}
</body></html>"""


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
    html = f"""<html><body>
    {_card('A111', 'VOLKSWAGEN GOLF', '2018', 'Diesel')}
    {_card('A111', 'VOLKSWAGEN GOLF', '2018', 'Diesel')}
    </body></html>"""
    soup = BeautifulSoup(html, "html.parser")
    assert len(_parse_cars(soup)) == 1
