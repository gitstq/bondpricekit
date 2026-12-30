"""BondPriceKit - zero-dependency fixed-coupon bond pricing toolkit.

Conventions: rates are annual decimals (0.05 = 5%), compounded ``frequency``
times per year. Pricing assumes settlement on a coupon date unless accrued
interest helpers are used explicitly. Years may be fractional only when
``years * frequency`` is a whole number of periods.
"""
from __future__ import annotations

import argparse
import json
import math
from dataclasses import asdict, dataclass

__all__ = [
    "CashFlow", "Bond", "cashflows", "bond_price", "yield_to_maturity",
    "macaulay_duration", "modified_duration", "convexity", "dv01",
    "accrued_interest", "clean_price", "dirty_price", "current_yield",
    "price_change_approx", "main",
]
__version__ = "1.0.0"


@dataclass(frozen=True)
class CashFlow:
    period: int          # 1-based coupon period index
    time_years: float    # years from settlement (coupon date)
    coupon: float
    principal: float
    total: float


def _validate(face, coupon_rate, years, frequency):
    if face <= 0:
        raise ValueError("face must be positive")
    if coupon_rate < 0:
        raise ValueError("coupon_rate must be non-negative")
    if years <= 0:
        raise ValueError("years must be positive")
    if not isinstance(frequency, int) or frequency <= 0:
        raise ValueError("frequency must be a positive integer")
    periods = years * frequency
    if abs(periods - round(periods)) > 1e-9:
        raise ValueError("years * frequency must be a whole number of periods")
    return int(round(periods))


def cashflows(face=100.0, coupon_rate=0.05, years=10.0, frequency=2):
    """Return the list of remaining CashFlow objects."""
    n = _validate(face, coupon_rate, years, frequency)
    coupon = face * coupon_rate / frequency
    flows = []
    for i in range(1, n + 1):
        principal = face if i == n else 0.0
        flows.append(CashFlow(i, i / frequency, coupon, principal,
                              coupon + principal))
    return flows


def bond_price(face=100.0, coupon_rate=0.05, yield_rate=0.05, years=10.0,
               frequency=2):
    """Price (per ``face``) on a coupon date at annual ``yield_rate``."""
    if yield_rate <= -frequency:
        raise ValueError("yield_rate must be greater than -frequency")
    flows = cashflows(face, coupon_rate, years, frequency)
    base = 1.0 + yield_rate / frequency
    return sum(cf.total / base ** cf.period for cf in flows)


def yield_to_maturity(price, face=100.0, coupon_rate=0.05, years=10.0,
                      frequency=2, tol=1e-12, max_iter=200):
    """Solve YTM for a given price via bisection + Newton refinement."""
    if price <= 0:
        raise ValueError("price must be positive")
    _validate(face, coupon_rate, years, frequency)
    lo, hi = -0.99 * frequency + 1e-9, 10.0
    # price decreases in yield; ensure bracket (expand hi if needed)
    while bond_price(face, coupon_rate, hi, years, frequency) > price:
        hi *= 2
        if hi > 1e6:
            raise ValueError("cannot bracket yield")
    for _ in range(max_iter):
        mid = (lo + hi) / 2
        p = bond_price(face, coupon_rate, mid, years, frequency)
        if abs(p - price) < tol:
            return mid
        if p > price:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def macaulay_duration(face=100.0, coupon_rate=0.05, yield_rate=0.05,
                      years=10.0, frequency=2):
    """Macaulay duration in years."""
    flows = cashflows(face, coupon_rate, years, frequency)
    base = 1.0 + yield_rate / frequency
    price = bond_price(face, coupon_rate, yield_rate, years, frequency)
    weighted = sum(cf.time_years * cf.total / base ** cf.period
                   for cf in flows)
    return weighted / price


def modified_duration(face=100.0, coupon_rate=0.05, yield_rate=0.05,
                      years=10.0, frequency=2):
    mac = macaulay_duration(face, coupon_rate, yield_rate, years, frequency)
    return mac / (1.0 + yield_rate / frequency)


def convexity(face=100.0, coupon_rate=0.05, yield_rate=0.05, years=10.0,
              frequency=2):
    """Convexity in years^2: (1/P) d2P/dy2 with periodic compounding."""
    flows = cashflows(face, coupon_rate, years, frequency)
    base = 1.0 + yield_rate / frequency
    price = bond_price(face, coupon_rate, yield_rate, years, frequency)
    total = sum(cf.total * cf.period * (cf.period + 1)
                / base ** (cf.period + 2) for cf in flows)
    return total / (frequency ** 2 * price)


def dv01(face=100.0, coupon_rate=0.05, yield_rate=0.05, years=10.0,
         frequency=2):
    """Price change (absolute) for a 1bp parallel yield increase."""
    price = bond_price(face, coupon_rate, yield_rate, years, frequency)
    mod = modified_duration(face, coupon_rate, yield_rate, years, frequency)
    return price * mod * 0.0001


def accrued_interest(face=100.0, coupon_rate=0.05, frequency=2,
                     days_since_coupon=None, days_in_period=None,
                     fraction=None):
    """Accrued interest. Give either ``fraction`` of the coupon period
    elapsed (0..1) or both day counts."""
    if face <= 0 or coupon_rate < 0:
        raise ValueError("face must be positive, coupon_rate non-negative")
    if not isinstance(frequency, int) or frequency <= 0:
        raise ValueError("frequency must be a positive integer")
    if fraction is None:
        if days_since_coupon is None or days_in_period is None:
            raise ValueError("give fraction or both day counts")
        if days_in_period <= 0:
            raise ValueError("days_in_period must be positive")
        fraction = days_since_coupon / days_in_period
    if not 0.0 <= fraction <= 1.0:
        raise ValueError("fraction must be between 0 and 1")
    return face * coupon_rate / frequency * fraction


def dirty_price(clean, accrued):
    """Full (dirty) price = clean price + accrued interest."""
    return clean + accrued


def clean_price(dirty, accrued):
    """Clean (quoted) price = dirty price - accrued interest."""
    return dirty - accrued


def current_yield(face=100.0, coupon_rate=0.05, price=100.0):
    if price <= 0:
        raise ValueError("price must be positive")
    return face * coupon_rate / price


def price_change_approx(face=100.0, coupon_rate=0.05, yield_rate=0.05,
                        years=10.0, frequency=2, dy=0.01):
    """Estimated price after yield shift ``dy`` using duration+convexity."""
    price = bond_price(face, coupon_rate, yield_rate, years, frequency)
    mod = modified_duration(face, coupon_rate, yield_rate, years, frequency)
    conv = convexity(face, coupon_rate, yield_rate, years, frequency)
    return price * (1.0 - mod * dy + 0.5 * conv * dy * dy)


@dataclass(frozen=True)
class Bond:
    face: float = 100.0
    coupon_rate: float = 0.05
    years: float = 10.0
    frequency: int = 2

    def __post_init__(self):
        _validate(self.face, self.coupon_rate, self.years, self.frequency)

    def cashflows(self):
        return cashflows(self.face, self.coupon_rate, self.years,
                         self.frequency)

    def price(self, yield_rate):
        return bond_price(self.face, self.coupon_rate, yield_rate,
                          self.years, self.frequency)

    def ytm(self, price):
        return yield_to_maturity(price, self.face, self.coupon_rate,
                                 self.years, self.frequency)

    def duration(self, yield_rate):
        return macaulay_duration(self.face, self.coupon_rate, yield_rate,
                                 self.years, self.frequency)

    def modified_duration(self, yield_rate):
        return modified_duration(self.face, self.coupon_rate, yield_rate,
                                 self.years, self.frequency)

    def convexity(self, yield_rate):
        return convexity(self.face, self.coupon_rate, yield_rate,
                         self.years, self.frequency)

    def dv01(self, yield_rate):
        return dv01(self.face, self.coupon_rate, yield_rate,
                    self.years, self.frequency)

    def accrued(self, fraction):
        return accrued_interest(self.face, self.coupon_rate,
                                self.frequency, fraction=fraction)

    def summary(self, yield_rate):
        price = self.price(yield_rate)
        return {
            "face": self.face, "coupon_rate": self.coupon_rate,
            "years": self.years, "frequency": self.frequency,
            "yield_rate": yield_rate, "price": price,
            "current_yield": current_yield(self.face, self.coupon_rate, price),
            "macaulay_duration": self.duration(yield_rate),
            "modified_duration": self.modified_duration(yield_rate),
            "convexity": self.convexity(yield_rate),
            "dv01": self.dv01(yield_rate),
        }


def _add_bond_args(p):
    p.add_argument("--face", type=float, default=100.0)
    p.add_argument("--coupon", type=float, default=0.05,
                   help="annual coupon rate as decimal, e.g. 0.05")
    p.add_argument("--years", type=float, default=10.0)
    p.add_argument("--frequency", type=int, default=2)


def main(argv=None):
    parser = argparse.ArgumentParser(prog="bondpricekit",
                                     description="Fixed-coupon bond pricing")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("price", help="price + analytics at a yield")
    _add_bond_args(p); p.add_argument("--yield", dest="yield_rate",
                                      type=float, required=True)
    p = sub.add_parser("ytm", help="yield to maturity for a price")
    _add_bond_args(p); p.add_argument("--price", type=float, required=True)
    p = sub.add_parser("cashflows", help="cash-flow table")
    _add_bond_args(p)
    p = sub.add_parser("accrued", help="accrued interest")
    _add_bond_args(p)
    p.add_argument("--fraction", type=float, default=None)
    p.add_argument("--days-since", type=float, default=None)
    p.add_argument("--days-in-period", type=float, default=None)
    p.add_argument("--clean", type=float, default=None,
                   help="also report dirty = clean + accrued")

    args = parser.parse_args(argv)
    bond = Bond(args.face, args.coupon, args.years, args.frequency)
    if args.cmd == "price":
        out = bond.summary(args.yield_rate)
    elif args.cmd == "ytm":
        y = bond.ytm(args.price)
        out = {"price": args.price, "ytm": y, "ytm_percent": y * 100}
    elif args.cmd == "cashflows":
        out = [asdict(cf) for cf in bond.cashflows()]
    else:
        acc = accrued_interest(args.face, args.coupon, args.frequency,
                               days_since_coupon=args.days_since,
                               days_in_period=args.days_in_period,
                               fraction=args.fraction)
        out = {"accrued_interest": acc}
        if args.clean is not None:
            out["clean_price"] = args.clean
            out["dirty_price"] = dirty_price(args.clean, acc)
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
