"""US stock examples. Each named expression occupies one line. Run with FinLab data."""
from finlab import data

data.set_market('us')
close = data.get('us_price:adj_close')
quote = data.get('us_price:close')
volume = data.get('us_price:volume')
momentum = close / close.shift(126) - 1
dollar_vol = (quote * volume).rolling(60, min_periods=20).mean()

net_income = data.get('us_income_statement:net_income')
equity = data.get('us_balance_sheet:total_stockholders_equity')
total_assets = data.get('us_balance_sheet:total_assets')
positive_equity = equity[equity > 0]
roe = net_income / positive_equity
roa = net_income / total_assets[total_assets > 0]

market_value = data.get('etl:us_market_value')
balance_currency = data.get('us_balance_sheet:reported_currency')
pb = (market_value / equity)[(equity > 0) & (balance_currency == 'USD')]

currency = data.get('us_income_statement:reported_currency')
earnings = net_income.rolling(4).sum()
same_currency = (currency == currency.shift(1)).rolling(3).sum() == 3
ttm_roe = (earnings / positive_equity)[same_currency & (currency == balance_currency)]
usd_ttm = (currency == 'USD').rolling(4).sum() == 4
valid = usd_ttm & earnings.notna()
pe = (market_value / earnings)[valid & (earnings != 0)]
earnings_yield = (earnings / market_value)[valid]
