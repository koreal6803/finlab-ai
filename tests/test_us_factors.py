"""Execute the same assignments that ship in Markdown, without an account or downloads."""
import runpy
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


class USFactors(unittest.TestCase):
    def test_examples(self):
        # A split and a cash dividend change quotes but leave total return flat.
        frame = lambda values: pd.DataFrame({'A': values})
        tables = {
            'us_price:adj_close': frame([49] * 127),
            'us_price:close': frame([100] * 125 + [50, 49]),
            'us_price:volume': frame([2] * 127),
            'etl:us_market_value': frame([200] * 11),
            'us_income_statement:net_income': frame([1, 2, 3, 4, -2, 1, None, 4, -1, 1, -4]),
            'us_income_statement:reported_currency': frame(['USD'] * 5 + ['EUR'] + ['USD'] * 5),
            'us_balance_sheet:total_stockholders_equity': frame([0, 10, 10, 10, -5, 10, 10, 10, 10, 10, 10]),
            'us_balance_sheet:total_assets': frame([0, 20, 20, 20, -5, 20, 20, 20, 20, 20, 20]),
            'us_balance_sheet:reported_currency': frame(['USD'] * 5 + ['EUR'] + ['USD'] * 5),
        }
        for key in ('us_income_statement:net_income', 'us_balance_sheet:total_stockholders_equity'):
            tables[key]['B'] = tables[key]['A']
        tables['us_income_statement:reported_currency']['B'] = 'EUR'
        tables['us_balance_sheet:reported_currency']['B'] = ['EUR'] * 5 + ['USD'] * 6
        data = SimpleNamespace(get=tables.__getitem__, set_market=lambda market: self.assertEqual(market, 'us'))
        with patch.dict(sys.modules, finlab=SimpleNamespace(data=data)):
            result = runpy.run_path(str(ROOT / 'examples/us_factors.py'))
        self.assertEqual(result['quote'].A.iloc[-3:].tolist(), [100, 50, 49])
        self.assertEqual(result['close'].A.iloc[-3:].tolist(), [49, 49, 49])
        self.assertEqual(result['momentum'].dropna().A.tolist(), [0])
        self.assertAlmostEqual(result['dollar_vol'].A.iloc[-1], 11798 / 60)
        for key, value in [('roa', .2), ('roe', .4), ('pb', 20)]:
            self.assertEqual(result[key].A[3], value)
            self.assertTrue(result[key].A.loc[[0, 4]].isna().all())
        # Reject a currency switch even if the last quarter matches the balance sheet.
        self.assertEqual(result['ttm_roe'].A.dropna().to_dict(), {3: 1, 10: 0})
        self.assertEqual(result['ttm_roe'].B.dropna().to_dict(), {3: 1})
        self.assertTrue(pd.isna(result['pb'].A[5]))
        self.assertEqual(result['earnings'].A.dropna().tolist(), [10, 7, 6, 0])
        # On the first all-USD window after the switch, one quarter is still missing.
        self.assertFalse(result['valid'].A[9])
        self.assertEqual(result['pe'].A.dropna().to_dict(), {3: 20, 4: 200 / 7})
        self.assertEqual(result['earnings_yield'].A.dropna().to_dict(), {3: .05, 4: .035, 10: 0})


if __name__ == '__main__':
    unittest.main()
