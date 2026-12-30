import json
import math
import subprocess
import sys
import unittest

from bondpricekit import (
    Bond, accrued_interest, bond_price, cashflows, clean_price, convexity,
    current_yield, dirty_price, dv01, macaulay_duration, modified_duration,
    price_change_approx, yield_to_maturity,
)


class TestCashflows(unittest.TestCase):
    def test_count_semiannual(self):
        self.assertEqual(len(cashflows(years=10, frequency=2)), 20)

    def test_coupon_amount(self):
        self.assertAlmostEqual(cashflows(face=100, coupon_rate=0.06)[0].coupon, 3.0)

    def test_final_includes_principal(self):
        last = cashflows()[-1]
        self.assertEqual(last.principal, 100.0)
        self.assertAlmostEqual(last.total, 102.5)

    def test_zero_coupon_single_principal(self):
        flows = cashflows(coupon_rate=0.0, years=5, frequency=1)
        self.assertTrue(all(f.coupon == 0 for f in flows))
        self.assertEqual(flows[-1].total, 100.0)

    def test_times(self):
        self.assertEqual(cashflows(years=1, frequency=4)[1].time_years, 0.5)

    def test_fractional_years_ok(self):
        self.assertEqual(len(cashflows(years=2.5, frequency=2)), 5)

    def test_bad_periods(self):
        with self.assertRaises(ValueError):
            cashflows(years=2.3, frequency=2)

    def test_validation(self):
        for kw in (dict(face=0), dict(coupon_rate=-0.01), dict(years=0),
                   dict(frequency=0), dict(frequency=1.5)):
            with self.assertRaises(ValueError):
                cashflows(**kw)


class TestPrice(unittest.TestCase):
    def test_par_when_yield_equals_coupon(self):
        self.assertAlmostEqual(bond_price(coupon_rate=0.05, yield_rate=0.05), 100.0, places=9)

    def test_premium_when_yield_below_coupon(self):
        self.assertGreater(bond_price(coupon_rate=0.06, yield_rate=0.04), 100.0)

    def test_discount_when_yield_above_coupon(self):
        self.assertLess(bond_price(coupon_rate=0.04, yield_rate=0.06), 100.0)

    def test_known_value_annual(self):
        # 100 face, 10% coupon, 3y annual, 12% yield
        expected = 10/1.12 + 10/1.12**2 + 110/1.12**3
        self.assertAlmostEqual(
            bond_price(coupon_rate=0.10, yield_rate=0.12, years=3, frequency=1),
            expected, places=9)

    def test_zero_coupon_price(self):
        self.assertAlmostEqual(
            bond_price(coupon_rate=0, yield_rate=0.05, years=10, frequency=1),
            100 / 1.05**10, places=9)

    def test_price_decreases_in_yield(self):
        prices = [bond_price(yield_rate=y) for y in (0.02, 0.04, 0.06, 0.08)]
        self.assertEqual(prices, sorted(prices, reverse=True))

    def test_face_scaling(self):
        self.assertAlmostEqual(bond_price(face=1000, yield_rate=0.04),
                               10 * bond_price(face=100, yield_rate=0.04))


class TestYtm(unittest.TestCase):
    def test_roundtrip(self):
        for y in (0.01, 0.03, 0.05, 0.09, 0.15):
            p = bond_price(coupon_rate=0.045, yield_rate=y, years=7)
            self.assertAlmostEqual(
                yield_to_maturity(p, coupon_rate=0.045, years=7), y, places=8)

    def test_par_ytm_equals_coupon(self):
        self.assertAlmostEqual(yield_to_maturity(100.0, coupon_rate=0.05), 0.05, places=8)

    def test_discount_ytm_above_coupon(self):
        self.assertGreater(yield_to_maturity(90.0, coupon_rate=0.05), 0.05)

    def test_negative_yield_possible(self):
        p = bond_price(coupon_rate=0.01, yield_rate=-0.005, years=5)
        self.assertAlmostEqual(yield_to_maturity(p, coupon_rate=0.01, years=5),
                               -0.005, places=7)

    def test_bad_price(self):
        with self.assertRaises(ValueError):
            yield_to_maturity(0)


class TestDurationConvexity(unittest.TestCase):
    def test_zero_coupon_duration_equals_maturity(self):
        self.assertAlmostEqual(
            macaulay_duration(coupon_rate=0, yield_rate=0.05, years=8, frequency=1),
            8.0, places=9)

    def test_duration_below_maturity_for_coupon_bond(self):
        self.assertLess(macaulay_duration(years=10), 10)

    def test_modified_less_than_macaulay(self):
        self.assertLess(modified_duration(yield_rate=0.05),
                        macaulay_duration(yield_rate=0.05))

    def test_modified_formula(self):
        mac = macaulay_duration(yield_rate=0.06, frequency=2)
        self.assertAlmostEqual(modified_duration(yield_rate=0.06, frequency=2),
                               mac / 1.03, places=12)

    def test_longer_maturity_longer_duration(self):
        self.assertGreater(macaulay_duration(years=20),
                           macaulay_duration(years=5))

    def test_convexity_positive(self):
        self.assertGreater(convexity(), 0)

    def test_dv01_positive_and_small(self):
        d = dv01()
        self.assertGreater(d, 0)
        self.assertLess(d, 1.0)

    def test_price_approx_close(self):
        approx = price_change_approx(yield_rate=0.05, dy=0.01)
        actual = bond_price(yield_rate=0.06)
        self.assertAlmostEqual(approx, actual, delta=0.05)

    def test_convexity_improves_approx(self):
        price = bond_price(yield_rate=0.05)
        linear = price * (1 - modified_duration(yield_rate=0.05) * 0.02)
        actual = bond_price(yield_rate=0.07)
        approx = price_change_approx(yield_rate=0.05, dy=0.02)
        self.assertLess(abs(approx - actual), abs(linear - actual))


class TestAccrued(unittest.TestCase):
    def test_half_period(self):
        self.assertAlmostEqual(accrued_interest(fraction=0.5), 1.25)

    def test_day_counts(self):
        self.assertAlmostEqual(
            accrued_interest(days_since_coupon=90, days_in_period=180), 1.25)

    def test_zero_and_full(self):
        self.assertEqual(accrued_interest(fraction=0), 0.0)
        self.assertAlmostEqual(accrued_interest(fraction=1), 2.5)

    def test_bad_fraction(self):
        with self.assertRaises(ValueError):
            accrued_interest(fraction=1.2)

    def test_missing_inputs(self):
        with self.assertRaises(ValueError):
            accrued_interest()

    def test_clean_dirty_roundtrip(self):
        self.assertAlmostEqual(clean_price(dirty_price(98.5, 1.25), 1.25), 98.5)

    def test_current_yield(self):
        self.assertAlmostEqual(current_yield(coupon_rate=0.05, price=95),
                               5 / 95)


class TestBondClassAndCli(unittest.TestCase):
    def test_bond_methods(self):
        b = Bond(coupon_rate=0.05, years=10)
        self.assertAlmostEqual(b.price(0.05), 100.0, places=9)
        self.assertAlmostEqual(b.ytm(b.price(0.04)), 0.04, places=8)
        self.assertEqual(len(b.cashflows()), 20)

    def test_summary_keys(self):
        s = Bond().summary(0.05)
        for k in ("price", "macaulay_duration", "modified_duration",
                  "convexity", "dv01", "current_yield"):
            self.assertIn(k, s)

    def test_bond_validation(self):
        with self.assertRaises(ValueError):
            Bond(face=-1)

    def run_cli(self, *args):
        r = subprocess.run([sys.executable, "-m", "bondpricekit", *args],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)

    def test_cli_price(self):
        out = self.run_cli("price", "--yield", "0.05")
        self.assertAlmostEqual(out["price"], 100.0, places=6)

    def test_cli_ytm(self):
        out = self.run_cli("ytm", "--price", "100")
        self.assertAlmostEqual(out["ytm"], 0.05, places=6)

    def test_cli_cashflows(self):
        out = self.run_cli("cashflows", "--years", "2")
        self.assertEqual(len(out), 4)

    def test_cli_accrued(self):
        out = self.run_cli("accrued", "--fraction", "0.5", "--clean", "98")
        self.assertAlmostEqual(out["dirty_price"], 99.25)


if __name__ == "__main__":
    unittest.main()
