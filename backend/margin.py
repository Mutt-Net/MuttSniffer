def calculate_margin(pull_price: float, ebay_avg: float) -> dict:
    pull = float(pull_price)
    avg = float(ebay_avg)
    if pull == 0:
        return {'cash': round(avg, 2), 'pct': 0.0}
    cash = round(avg - pull, 2)
    pct = round((cash / pull) * 100, 1)
    return {'cash': cash, 'pct': pct}
