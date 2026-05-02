from backend.margin import calculate_margin


def test_standard_margin():
    r = calculate_margin(28.00, 47.00)
    assert r == {'cash': 19.0, 'pct': 67.9}


def test_negative_margin():
    r = calculate_margin(28.00, 20.00)
    assert r == {'cash': -8.0, 'pct': -28.6}


def test_zero_pull_price_guard():
    r = calculate_margin(0, 50.00)
    assert r == {'cash': 50.0, 'pct': 0.0}


def test_exact_doubling():
    r = calculate_margin(10.00, 20.00)
    assert r == {'cash': 10.0, 'pct': 100.0}
