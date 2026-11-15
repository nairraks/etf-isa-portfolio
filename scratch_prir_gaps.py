import pandas as pd
from etf_utils.data_provider import DataProvider

provider = DataProvider()
prices = provider.get_historical_prices('PRIR')
close = prices['close'].dropna()

# Overall period
start = pd.Timestamp('2025-05-12')
end = pd.Timestamp('2026-04-19')
close_period = close.loc[start:end]

# Expected business days
expected = pd.bdate_range(start, end)
actual_dates = set(close_period.index.normalize())
expected_dates = set(expected)

missing = sorted(expected_dates - actual_dates)
print(f'Expected bdays: {len(expected_dates)}')
print(f'Actual data points: {len(close_period)}')
print(f'Missing days: {len(missing)}')
print()
print('Missing dates:')
for d in missing:
    print(f'  {d.date()} ({d.strftime("%A")})')
