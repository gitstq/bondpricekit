# BondPriceKit

A zero-dependency Python 3 toolkit for fixed-coupon bond pricing: bond price, yield to maturity (YTM) solved numerically, Macaulay and modified duration, convexity, DV01, accrued interest, dirty/clean price conversion, cash-flow schedules, and a CLI.

Conventions: rates are annual decimals (`0.05` = 5%) compounded `frequency` times per year. Pricing assumes settlement on a coupon date; `years * frequency` must be a whole number of periods.

## Features

- Cash-flow schedule: coupon, principal, and total per period
- Bond price with automatic premium/discount/par behaviour
- YTM via bisection, including negative yields
- Duration, modified duration, convexity, DV01, current yield
- Accrued interest (period fraction or actual day counts), dirty/clean conversion
- Duration-plus-convexity price-change approximation

## Installation

No installation needed; Python 3.8+ only. Drop `bondpricekit.py` into your project and import it, or run inside a cloned checkout.

## Usage

```python
from bondpricekit import Bond, accrued_interest

bond = Bond(face=100, coupon_rate=0.045, years=7, frequency=2)
print(bond.price(0.04))          # 103.0266... premium
print(bond.ytm(103.0266))        # about 0.04
print(bond.summary(0.04))        # price/duration/convexity/DV01 at a glance
print(bond.cashflows()[-1])      # final cash flow (includes principal)
print(accrued_interest(fraction=0.5))  # half a coupon period accrued
```

CLI:

```bash
python3 -m bondpricekit price --coupon 0.045 --yield 0.04 --years 7
python3 -m bondpricekit ytm --price 95 --coupon 0.05 --years 10
python3 -m bondpricekit cashflows --years 2
python3 -m bondpricekit accrued --fraction 0.5 --clean 98
```

## API

| Function | Description |
|---|---|
| `cashflows(face, coupon_rate, years, frequency)` | Cash-flow list |
| `bond_price(..., yield_rate)` | Price on a coupon date |
| `yield_to_maturity(price, ...)` | Solve YTM from price |
| `macaulay_duration / modified_duration / convexity / dv01` | Risk measures |
| `accrued_interest(fraction= or days_since_coupon/days_in_period)` | Accrued interest |
| `dirty_price(clean, accrued)` / `clean_price(dirty, accrued)` | Dirty/clean conversion |
| `current_yield(face, coupon_rate, price)` | Current yield |
| `price_change_approx(..., dy)` | Duration+convexity approximated price |
| `Bond` class | Object-oriented wrapper including `summary()` |

## Tests

```bash
python3 -m unittest -v
```

43 unittest cases cover cash flows, pricing, YTM round-trips, duration/convexity, accrued interest, and the CLI.

## License

MIT, see [LICENSE](LICENSE).
