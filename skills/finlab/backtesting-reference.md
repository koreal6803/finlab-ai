# Backtesting Reference

## Overview

The FinLab backtesting framework allows you to simulate trading strategies using historical data. The `backtest.sim()` function is the core tool for evaluating strategy performance, supporting various parameters for rebalancing, transaction costs, stop-loss/take-profit, and more.

---

## backtest.sim

Simulate the equity curve of a stock portfolio based on its position history and market data. Set the rebalancing frequency, transaction costs, stop loss and take profit as needed. In a parameter sweep, a fully cached prefetch stays quiet. Downloads still show progress.

**Import:**
```python
from finlab import backtest
```

**Signature:**
```python
sim(
    position: Union[pd.DataFrame, pd.Series],
    resample: Union[str, pd.DatetimeIndex, pd.DataFrame, pd.Series, list[datetime.datetime], None] = None,
    resample_offset: Union[str, None] = None,
    trade_at_price: Union[str, pd.DataFrame] = 'close',
    position_limit: float = 1,
    fee_ratio: Union[float, None] = None,   # None -> market default (TW: 1.425/1000)
    tax_ratio: Union[float, Mapping[str, float], None] = None,   # None -> market default (TW: by security, see below)
    name: str = '未命名',
    stop_loss: Union[float, pd.DataFrame, None] = None,
    take_profit: Union[float, pd.DataFrame, None] = None,
    trail_stop: Union[float, None] = None,
    trail_stop_activation: Union[float, None] = None,
    touched_exit: bool = False,
    retain_cost_when_rebalance: bool = False,
    stop_trading_next_period: bool = True,
    live_performance_start: Union[str, None] = None,
    mae_mfe_window: int = 0,
    mae_mfe_window_step: int = 1,
    market: Union[None, Market] = None,
    upload: Union[bool, None] = None,
    *,
    end_date: Union[str, datetime.date, pd.Timestamp, None] = None,
    retain_initial_cash: bool = False,
    limit_up_down: bool = False,
    no_fill_on_missing_price: bool = False,
    daily_exit: bool = False,
    metrics_only: bool = False,
) -> Union[report.Report, Metrics]   # Metrics when metrics_only=True
```

### Parameters

#### position
- **Type:** `Union[pd.DataFrame, pd.Series]`
- **Required:** Yes
- **Description:** A pandas DataFrame or Series representing the buy/sell signals (True indicates holding, False indicates no position). For short positions, negative values can be used. The index should be a DatetimeIndex, and the columns should represent stock IDs.

#### resample
- **Type:** `Union[str, pd.DatetimeIndex, DataFrame, Series, None]`
- **Default:** `None`
- **Description:** Pass a frequency such as `'M'` or the signal dates. For “pick 20 stocks once a year and hold for a year”, use `sim(position, resample=yearly_dates)`. By default, changes to the daily list between those dates do not trigger trades. Stops still apply. With `resample=None`, any change to the list rebalances the whole portfolio.

#### resample_offset
- **Type:** `Union[str, None]`
- **Default:** `None`
- **Description:** Time offset (e.g., '1D', '7D') applied to rebalance dates; see [best-practices.md](best-practices.md#pattern-6-adjust-rebalance-offset) for which offsets are safe.

#### trade_at_price
- **Type:** `Union[str, pd.DataFrame]`
- **Default:** `'close'`
- **Description:** Specifies which market price to use in the simulation. Options include 'close', 'open', 'open_close_avg', 'high_low_avg', or a custom DataFrame with price data. A custom DataFrame sets fill prices only; daily valuation and close-based stops still use the adjusted close, so pass adjusted prices (e.g. `etl:adj_open` in Taiwan).

#### position_limit
- **Type:** `float`
- **Default:** `1`
- **Description:** Limit for the maximum weight assigned to any single asset (e.g., 0.2 for 20%).

#### fee_ratio
- **Type:** `Union[float, None]`
- **Default:** `None` → market-specific *(v1.5.9)* — TW: `1.425/1000`, US: resolved from the active `Market` subclass
- **Description:** Commission fee ratio applied during trades. When not explicitly provided, `sim()` consults the target `Market` for its default instead of hardcoding TW-market values, so US/CB backtests use the correct fee schedule automatically.

#### tax_ratio
- **Type:** `Union[float, Mapping[str, float], None]`
- **Default:** `None` → market-specific *(v1.5.9)* — US: `0`; TW: by the security sold and the sale date, so stocks and ETFs can share one portfolio:
  - Stocks 0.3%; ETFs (leveraged and inverse included), ETNs and depositary receipts 0.1%; REITs 0
  - Bond ETFs 0 from 2017, actively managed bond ETFs 0 from 2027; 0.1% before
- **Description:** Transaction tax ratio applied to sales. Leave it out for Taiwan ETFs: `tax_ratio=3/1000` overcharges them. A number applies to every security. A dict such as `{'0050': 0.001}` sets only the symbols it names. `report.tax_ratio` is one number, the average by traded value when ratios differ.
- **finlab 2.3.32 and earlier:** TW charges 0.3% on everything and only a number is accepted; pass the ETF ratio above as one number, e.g. `tax_ratio=0.001`. Pass `tax_ratio=0.003` on later versions to reproduce those results.

#### name
- **Type:** `str`
- **Default:** `'未命名'`
- **Description:** Name for the strategy (for reporting purposes).

#### stop_loss
- **Type:** `Union[float, pd.DataFrame, None]`
- **Default:** `None`
- **Description:** Stop loss percentage threshold. If set to None, stop loss is disabled. *(v2.2.7)* A date × stock DataFrame sets thresholds per cell; a NaN or 0 cell means no stop.

#### take_profit
- **Type:** `Union[float, pd.DataFrame, None]`
- **Default:** `None`
- **Description:** Take profit percentage threshold. If set to None, take profit is disabled. *(v2.2.7)* DataFrame thresholds work as in `stop_loss`.

#### trail_stop
- **Type:** `Union[float, None]`
- **Default:** `None`
- **Description:** Giveback from peak return, measured relative to the current cost basis. `None` disables the trailing stop. For a long position with `trade_at_price='close'` and `touched_exit=False`, an armed trailing stop signals an exit when `(peak_price - close) / cost_basis > abs(trail_stop)`. Equality does not trigger (floating-point rounding can affect boundary comparisons). The signal fills on the next bar at the configured execution price, not at a guaranteed stop price.
- **Example:** With cost basis 100, peak 150, `trail_stop=0.15` and `trail_stop_activation=0.20`, the trail is armed at +20% and the exit boundary is `150 - 0.15 * 100 = 135`. A close of 136 does not trigger; 135 is equality; 134 signals an exit. If the following bar closes at 133, close-price execution fills at 133. This is a 15-percentage-point return giveback, not a 15% fall from 150 (which would give 127.5).
- **Rebalancing:** With the default `retain_cost_when_rebalance=False`, rebalancing resets the cost basis and tracked extrema; apply the formula within each unchanged-cost segment, not across the entire trade using its first entry price. `True` retains the cost basis. Intraday touch exits and short positions use their respective engine rules; the close-price long formula above should not be generalized to those paths.

#### trail_stop_activation *(v2.0.12)*
- **Type:** `Union[float, None]`
- **Default:** `None`
- **Description:** Profit threshold that must be reached before `trail_stop` is armed (e.g. `0.20` means +20%). For a long position, activation occurs when the tracked peak price / current cost basis is at least `1 + abs(trail_stop_activation)`. Before activation, configured `stop_loss` and `take_profit` still apply. `None` or `0` arms the trail immediately. Supported for long and short positions in `sim()`; in `hold_until()` this parameter controls the long-rotation trailing-take-profit path.

#### touched_exit
- **Type:** `bool`
- **Default:** `False`
- **Description:** Flag to enable price touch exit logic. Use with caution as it may affect candle details.

#### retain_cost_when_rebalance
- **Type:** `bool`
- **Default:** `False`
- **Description:** Whether to carry forward the original cost basis when rebalancing positions.

#### stop_trading_next_period
- **Type:** `bool`
- **Default:** `True`
- **Description:** When `True`, a stock exited by stop loss/take profit is not bought back at the next rebalance.

#### mae_mfe_window
- **Type:** `int`
- **Default:** `0`
- **Description:** Window length for calculating maximum adverse excursion (MAE) and maximum favorable excursion (MFE).

#### mae_mfe_window_step
- **Type:** `int`
- **Default:** `1`
- **Description:** Step interval for the MAE/MFE analysis.

#### upload
- **Type:** `Union[bool, None]`
- **Default:** `None`
- **Description:** Whether to upload the strategy performance report after simulation. `None` (default) uploads only when `FINLAB_FORCED_STRATEGY_NAME` is set (cloud-scheduled runs, notebooks run on the FinLab Studio website); since *v2.1.0* `FINLAB_STRATEGY_NAME` alone is not enough (before 2.1.0 it also triggered an upload). Local scripts, Jupyter and Colab therefore do not upload unless you pass `upload=True` or call `report.upload()` on the returned report. `upload=False` never uploads.

#### end_date *(v2.0.22)*
- **Type:** `Union[str, datetime.date, pd.Timestamp, None]` (keyword-only)
- **Default:** `None`
- **Description:** Inclusive cutoff for positions, prices and the report. A bare date includes the entire day; positions still held at the cutoff remain open in `report.trades`. `None` infers the end from signal spacing.

#### retain_initial_cash *(v2.3.5)*
- **Type:** `bool` (keyword-only)
- **Default:** `False`
- **Description:** Keep the equity curve from the first position date (no earlier than available price history), including leading all-cash or flat-price periods; a start on a non-trading day carries forward the preceding NAV. The report, `daily_creturn`, benchmark and CAGR/Sharpe/start date (also with `metrics_only`) use this full period; trades and resampling are unchanged. `False` trims the leading flat NAV as before. For a fixed comparison period, slice `position` to the start and pass `end_date`, e.g. `sim(position.loc['2021-01-04':], retain_initial_cash=True, end_date='2024-12-31', upload=False)`.

#### limit_up_down *(v2.3.13)*
- **Type:** `bool` (keyword-only)
- **Default:** `False`
- **Description:** Taiwan ordinary shares only; other markets raise `ValueError`. When `True`, a stock locked limit-up for the whole day (one-price bar) skips the buy and that weight stays in cash; a stock locked limit-down keeps the holding and retries the sale on each following tradable bar at `trade_at_price`, stop-loss exits included. Uses raw OHLC, tick-rounded 7%/10% limits and official corporate-action limits; excludes the first five quoted sessions and non-four-digit share codes. Daily bars model only full-day locks, not order queues or intraday reopening. `False` leaves fills unchanged.

#### no_fill_on_missing_price *(v2.3.18)*
- **Type:** `bool` (keyword-only)
- **Default:** `False`
- **Description:** When `True`, missing `trade_at_price` prices prevent fills: a sale keeps its shares and tied-up funds until the first tradable bar; a skipped buy stays in cash until the next rebalance. Other stocks cannot use proceeds from an unfilled sale; a stock selected again continues holding. Delisting handling is unchanged. Not supported for futures. `False` preserves the existing fill behavior.

#### daily_exit *(v2.3.30)*
- **Type:** `bool` (keyword-only)
- **Default:** `False`
- **Description:** Use `sim(daily_position, resample='M', daily_exit=True)` only when the strategy calls for daily exits and same-period reentries between scheduled selections. Supply a frequency or dates and a long-only boolean position. The first signal and each rebalance reset equal-weight budgets. A stock that leaves the list is sold for cash. If it returns before the next rebalance, it can buy back only up to its budget and available cash. Other stocks keep their shares. A stock without a budget waits for the next selection. Signals fill on the next trading day. Missing-price sales wait and cannot fund purchases. Futures are unsupported.
- **Compatibility:** Check `'daily_exit' in inspect.signature(sim).parameters` before using this option on older installations. From 2.3.20, versions without it use `sim(daily_position, resample=None, rebalance_dates=dates)` with explicit dates for the same exits and reentries. This legacy keyword is deprecated on versions with `daily_exit`.

#### metrics_only
- **Type:** `bool` (keyword-only)
- **Default:** `False`
- **Description:** Return a `Metrics` object (same type as `report.metrics`) without constructing a full `Report`. Faster for parameter sweeps; return-series metrics such as CAGR, Sharpe ratio and max drawdown remain available.

### Returns

An instance of `Report` containing performance metrics, trades, and additional analyses.

---

## Report Class Reference

The `sim()` function returns a `Report` object with multiple APIs for accessing performance metrics.

### Method 1: `report.metrics` (Recommended for single metrics)

Access individual metrics via the `Metrics` instance:

```python
report = sim(position, resample="M", upload=False)

# Individual metric methods
print(f"Annual Return: {report.metrics.annual_return():.2%}")
print(f"Sharpe Ratio: {report.metrics.sharpe_ratio():.2f}")
print(f"Max Drawdown: {report.metrics.max_drawdown():.2%}")
```

### Method 2: `report.get_stats()` (Returns dictionary)

Returns a flat dictionary with all stats. Useful for batch access:

```python
stats = report.get_stats()

# Dictionary keys (note: different names than metrics methods!)
print(f"Annual Return: {stats['cagr']:.2%}")
print(f"Sharpe Ratio: {stats['daily_sharpe']:.2f}")
print(f"Max Drawdown: {stats['max_drawdown']:.2%}")
print(f"Win Ratio: {stats['win_ratio']:.2%}")
print(f"Total Return: {stats['total_return']:.2%}")
```

**Available keys in `get_stats()`:**
- `cagr` - Compound Annual Growth Rate
- `daily_sharpe` - Daily Sharpe ratio (equals `get_metrics()['ratio']['sharpeRatio']`)
- `monthly_sharpe` - Monthly Sharpe ratio
- `max_drawdown` - Maximum drawdown (negative value)
- `win_ratio` - Win rate of closed trades
- `total_return` - Total cumulative return
- `start` - Backtest start date (string)
- `end` - Backtest end date (string)
- `return_table` - Dict of monthly returns by year

### Method 3: `report.get_metrics()` (Structured nested dictionary)

Returns a nested dictionary organized by category:

```python
metrics = report.get_metrics()

# Structured access
print(metrics['profitability']['annualReturn'])
print(metrics['ratio']['sharpeRatio'])
print(metrics['risk']['maxDrawdown'])
```

**Categories:**
- `backtest` - startDate, endDate, feeRatio, taxRatio, market, freq
- `profitability` - annualReturn, alpha, beta, avgNStock, maxNStock
- `risk` - maxDrawdown, avgDrawdown, avgDrawdownDays, valueAtRisk
- `ratio` - sharpeRatio, sortinoRatio, calmarRatio, volatility
- `winrate` - winRate, m12WinRate, expectancy, mae, mfe
- `liquidity` - capacity, disposalStockRatio, warningStockRatio

**Sortino and its check-up threshold:** Reports with
`metrics['backtest']['sortinoMethod'] == 'downside_deviation'` use
`sqrt(mean(min(excess_return, 0)**2))` over all valid returns (above-target
returns contribute zero). The check-up passes at Sortino > 1.6.
Older saved reports without this marker retain the > 1.8 threshold.
The new calculation generally lowers positive Sortino values, so recompute
both strategies with the same FinLab version before comparing them.
The 1.6 threshold approximates the former 1.8 standard but may change
individual strategies' pass/fail results.

### `report.to_html()` — the canonical deliverable

**Signature:**
```python
report.to_html(path: str, title: str | None = None) -> None
```

**Parameters:**
- `path` (str, required): output file path; pass a `.html` filename, the file is written in place
- `title` (str, optional, *v2.0.12*): browser-tab title for the exported page. Defaults to `FinLab Report`, not the `sim(name=...)` strategy name. Set this when delivering several reports so the user can tell tabs apart at a glance. The FinLab favicon is bundled into the file automatically (also v2.0.12).

**What the file contains:** a single self-contained HTML page (open in any browser, no server) with
- equity curve and benchmark overlay
- drawdown chart and drawdown table
- monthly / annual return heatmap
- full metric panel (CAGR, Sharpe, Sortino, Calmar, MDD, win rate, MAE/MFE, beta/alpha, capacity)
- trade-by-trade table of the most recent 500 trades — entry/exit dates, prices, position size, return, holding days

**When to use:** after any `sim()` call the user will review (batch-run exception: see SKILL.md Step 4.5). It is the file the user actually opens to evaluate the strategy. Print-only summaries hide the equity curve and trade list and are not a substitute.

```python
report = sim(position, resample="M", upload=False)
report.to_html("report.html")
# tell the user the path; they open it in a browser
```

For multiple strategies in one session, use descriptive filenames and per-report tab titles so the user can tell them apart without opening the file:
```python
sim(pos_a, name="Momentum").to_html("momentum.html", title="Momentum")
sim(pos_b, name="Value").to_html("value.html", title="Value")
```

### Save a local strategy in Studio

**Signature:** `report.upload(name=None, *, code=None)`

- `name` (`str | None`, default `None`): upload target. Reusing the same name updates the same strategy. Studio's current strategy environment overrides this name; check that before uploading.
- `code` (`str | None`, keyword-only, default `None`): the complete Python source, saved as one notebook code cell in that strategy. Omit it for a report-only upload that leaves existing code unchanged. No source is captured automatically.
- Returns `True` on the normal local login path only after reading back the saved notebook and matching its version and source. An error dictionary can mean the report uploaded but program saving or verification failed. Reload Studio before retrying. Other execution environments may return a status dictionary; the result is never a strategy ID.

Use the supported browser login (`python -m finlab login`) or its headless credentials; legacy API tokens cannot save code. If `code` is not accepted, upgrade FinLab. Before uploading, confirm the target name with the user's request; a same-name strategy's report and code will be updated. Do not invent a new deployment or schedule.

Put the complete, reusable program in `strategy.py`, with a `report = sim(..., upload=False)` result. Keep login secrets and upload steps out of that file so Studio can run its saved code. Run your own file from a separate uploader:

```python
from pathlib import Path
import runpy

path = Path("strategy.py")
source = path.read_text(encoding="utf-8")
report = runpy.run_path(str(path))["report"]
result = report.upload(name="My Momentum Strategy", code=source)
if result is not True:
    raise RuntimeError(result)
```

After creating or updating, open that exact strategy in [Studio](https://studio.finlab.finance/strategies), check its code against the selected local file, and reload to confirm it persists. Do not report that code was saved based on a report-only upload's `True`. Updating uses the same `name` and full updated source. The save service rejects notebook cell loss rather than discarding existing cells; preserve those in Studio or choose a separate name. No cloud deployment, schedule or broker order is created.

### Other Useful Methods

```python
# Display interactive report inside Jupyter / IPython only
report.display()

# Get every trade as a DataFrame
trades_df = report.get_trades()

# Persist the full Report object (for later re-rendering / programmatic access)
from finlab.core.report import Report
report.to_pickle("report.pkl")
loaded_report = Report.from_pickle("report.pkl")

# Run specific analysis modules (also rendered into to_html output)
report.run_analysis("Drawdown")
# Requires: pip install plotly
report.run_analysis("MaeMfe")

# ASCII fallback for terminals without a browser — supplement, not replacement
# Requires: pip install 'finlab[terminal]'
report.to_terminal()
report.to_terminal(height=8, width=60, show_benchmark=False)
```

### Key Attribute Mappings

| Desired Metric | `report.metrics.X()` | `report.get_stats()['X']` |
|----------------|----------------------|---------------------------|
| Annual Return | `annual_return()` | `'cagr'` |
| Sharpe Ratio | `sharpe_ratio()` | `'daily_sharpe'` |
| Max Drawdown | `max_drawdown()` | `'max_drawdown'` |
| Win Rate | `win_rate()` (includes open trades) | `'win_ratio'` (closed trades only) |
| Total Return | - | `'total_return'` |

---

## Example Usage

### Basic Example

```python
import pandas as pd
from finlab import backtest

# Example position DataFrame with dates as index
position = pd.DataFrame({
    '2330': [0, 1, 1],
    '1101': [0.2, 0, 0],
    '2454': [0.4, 0, 0]
}, index=pd.to_datetime(['2021-12-31', '2022-03-31', '2022-06-30']))

report = backtest.sim(position)
report.to_html("report.html")
```

### Advanced Example with Stop Loss and Take Profit

```python
from finlab import data, backtest

close = data.get('etl:adj_close')
pb = data.get('price_earning_ratio:股價淨值比')

# Define entry and exit conditions
entries = close > close.average(20)
exits = close < close.average(60)

# Create position with ranking
position = entries.hold_until(exits, nstocks_limit=10, rank=-pb)

# Backtest with stop loss and take profit
report = backtest.sim(
    position,
    resample='M',
    stop_loss=0.1,      # 10% stop loss
    take_profit=0.2,    # 20% take profit
    name='MA Strategy with SL/TP'
)

# Display metrics + write the report
print(report.get_metrics())
report.to_html("ma_strategy.html")
```

---

## Strategy Development Workflow

### Step 1: Fetching Data

Gather the necessary data using `data.get()`, including historical prices, volume, and any relevant indicators.

**Important Notes:**
- Use `with data.universe(...)` ONLY to scope `data.get(...)` calls; do NOT wrap position DataFrame operations
- When specifying category/exclude_category, use industry names only (no numeric codes like '28')

**Example:**
```python
from finlab import data

close = data.get('etl:adj_close')
volume = data.get('price:成交股數')
revenue = data.get('monthly_revenue:當月營收')
```

---

### Step 2: Factor Creation

Create factors or indicators that will be used in your strategy.

**Available Methods:**
- `average`, `rolling(n).mean`, `rolling(n).std`, `rolling(n).max`, `rolling(n).min`
- `is_largest`, `is_smallest`
- `sustain`, `rise`, `fall`
- `industry_rank`, `quantile_row`
- Arithmetic operators: `+`, `-`, `*`, `/`
- Comparison operators: `==`, `!=`, `<`, `<=`, `>`, `>=`
- Logical operators: `&`, `|`, `~`

**Important Notes:**
- Do not use `==` for floating point comparisons; compare within a tolerance band ([example](best-practices.md#-dont-use--for-float-comparisons))
- Be cautious with `&` and `|` operators; ensure proper parentheses to avoid precedence issues
- Never use `reindex()` or `reindex_like()`, including on final positions; use `sim(position, resample=...)` for schedules. FinlabDataFrame arithmetic, comparisons and boolean indexing automatically align dates and stock columns, including quarterly financial statements versus daily prices. For example, use `sales_to_price = eps_sales / data.get("price:收盤價")` directly.
- Do not use for loops to iterate over rows or columns. Use vectorized operations instead

**Example:**
```python
# Calculate moving averages
sma20 = close.average(20)
sma60 = close.average(60)

# Revenue growth
rev_growth = revenue.pct_change(12)

# Combine multiple conditions
strong_momentum = (close > sma20) & (close > sma60)
```

---

### Step 3: Construct Position

Define the DataFrame structure for your trading positions. The index should be a DatetimeIndex, and the columns should represent stock IDs. Use boolean values to indicate whether to hold or not, or numeric values for position sizes.

**Important Notes:**
- If user does not mention the sell condition, you can just use `position = a & b & c`
- Without sell condition, the position will be held until the end of the resample period, which is recommended, since we can set stop loss or take profit in the sim function
- If user mentions the sell condition, it is recommended to use `position = buy.hold_until(sell)` where buy is `(a & b & c)` and sell is `(a | b | c)`
- Use `&` and `|` to combine multiple conditions, and use parentheses to ensure correct precedence
- DO NOT use for loop to iterate over rows or columns. FinlabDataFrame already has aligned indices and columns for you

**Example:**
```python
# Simple position without explicit sell condition
position = (close > sma20) & (rev_growth > 0.1)

# Position with entry and exit signals
buy = (close > sma20) & (volume > volume.average(20))
sell = (close < sma60) | (rev_growth < 0)
position = buy.hold_until(sell, nstocks_limit=10)
```

---

### Step 4: Backtest the Strategy

Test your strategy's performance and make adjustments as needed.

**Associated Methods:**
- `backtest.sim`
- `report.to_html` — write the FinLab HTML report (emit for any backtest the user will review)
- `report.get_metrics`
- `report.display` (Jupyter only)

**Important Notes:**
- Use the `sim` function to simulate performance based on your position DataFrame
- If monthly revenue is used (as variable `rev`), please set `resample` to `rev.index`
- If user not mention, please set `resample` to 'ME' or 'Q' to avoid overtrading
- Use `print(report.get_metrics())` to extract performance metrics
- **Call `report.to_html("report.html")` for any backtest the user will review** so they have a browsable report with equity curve, drawdown, monthly returns, and the trade table. Print-only output is not enough.
- If scoping tradable universe at simulation time, you may wrap the backtest call with `with data.universe(...)` — but NEVER wrap factor/position calculations inside that context

**Example:**
```python
from finlab import backtest

# Simple backtest
report = backtest.sim(position, resample='M')

# Backtest with universe filtering
with data.universe(market='TSE_OTC', exclude_category='金融'):
    report = backtest.sim(position, resample='Q')

# Inspect metrics + write the FinLab HTML report
print(report.get_metrics())
report.to_html("report.html")  # the file is what the user opens
```

---

## Lookahead Bias Self-Check — `verify_strategy()`

*(v1.5.8)* `verify_strategy(strategy)` reruns a zero-argument function that fetches data and returns the `Report` from `sim()`, truncating data at historical dates, and returns a `VerifyResult` whose `.passed` is `False` when lookahead bias is detected. See [best-practices.md](best-practices.md#-use-verify_strategy-to-auto-detect-lookahead-bias) for the example, parameters, and result fields.

---

## Exception Hierarchy — `finlab.exceptions`

*(v2.0.0)* Quota, missing-dataset and signed-download failures raise `DataError` subclasses. VIP-only refusals and partial download failures raise built-in `RuntimeError`, and `sim()` input errors raise `ValueError` / `TypeError`:

```python
from finlab.exceptions import (
    FinlabError,      # root — catch-all for finlab-specific errors
    DataError,        # data fetch / parsing / schema
    BacktestError,    # defined but not raised
    AuthError,        # login / token refresh
    ConfigError,      # invalid configuration
)

try:
    report = backtest.sim(position, resample='M')
except DataError:
    logger.error("data layer failure — abort run")
except (ValueError, TypeError) as e:
    logger.warning(f"backtest failed: {e}")
```

Catch `DataError` first: some download errors also subclass `ValueError`.

---

## Related References

- [FinlabDataFrame Reference](dataframe-reference.md) - Learn about enhanced DataFrame methods
- Use `data.search('keyword')` to explore available data sources (use Traditional Chinese keywords for TW market, English for US market)
- [Factor Examples](factor-examples.md) - See complete strategy examples
- [Factor Analysis Reference](factor-analysis-reference.md) - Analyze factor performance
