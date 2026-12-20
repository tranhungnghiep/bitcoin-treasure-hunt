"""Reproduce the two tables, delay example and reserve calculation in draft 0.3."""
import csv
from fractions import Fraction as F
from math import isclose
from pathlib import Path
from replay import compare, monthly

ROOT = Path(__file__).resolve().parents[1]


def allowance(value, period, blocks):
    """Gross satoshis before rounding. The ordinary fee is paid from this amount."""
    if value < 0 or period <= 0 or blocks < 0:
        raise ValueError("Use a positive period and nonnegative value and delay")
    return F(value * period, period + blocks)


def table1():
    times = (0, 0.5, 1, 2, 4, 10)
    rules = (("fixed", lambda t: 0.25),
             ("exponential", lambda t: 2 ** (-t)),
             ("hyperbolic", lambda t: 1 / (1 + t)))
    yield ["rule", "activation_pct", "half_T_pct", "T_pct", "2T_pct", "4T_pct", "10T_pct"]
    for name, rule in rules:
        yield [name] + [f"{100 * rule(t):.2f}" for t in times]


def table2(value=120_000, fee=1_000):
    """Two separate claims. Derive the matching fixed share from the two gross allowances."""
    if value <= 0 or fee < 0:
        raise ValueError("Use a positive value and nonnegative fee")
    early, late = allowance(value, 1, 0), allowance(value, 1, 2)
    average = (early + late) / 2
    yield ["rule", "net_at_H_sat", "net_at_2T_sat", "total_deposit_sat"]
    for name, first, second in (("quarter", F(value, 4), F(value, 4)),
                                 ("hyperbolic", early, late),
                                 ("matched", average, average)):
        if min(first, second) < fee:
            raise ValueError("A fee exceeds at least one gross allowance")
        yield [name, first - fee, second - fee, 2 * value - first - second]


def delays(value=120_000, payment=119_000, period=990):
    """Negative headroom means the payment itself exceeds the allowance."""
    yield ["blocks_after_H", "gross_sat", "fee_headroom_sat"]
    for t in range(11):
        gross = allowance(value, period, t)
        yield [t, f"{float(gross):.6f}", f"{float(gross - payment):.6f}"]


def reserve(deposits, rate):
    if not 0 <= rate <= 1:
        raise ValueError("Rate must lie between 0 and 1")
    balance = 0
    for deposit in deposits:
        paid = balance * rate
        balance += deposit - paid
        yield paid, balance


def main():
    out = ROOT / "results"
    out.mkdir(exist_ok=True)
    for name, rows in (("shares", table1()), ("claims", table2()), ("wallet", delays())):
        with (out / (name + ".csv")).open("w", newline="") as file:
            csv.writer(file, lineterminator="\n").writerows(rows)
    print("Example reserve payout in the next block (sat):",
          list(reserve([80_000, 0], F(1, 100)))[1][0])
    rows = list(compare(monthly(), 12, phase=0.5, beta=1/12))
    for row in rows[:2]:
        assert isclose(row["total_btc"], rows[0]["total_btc"])
        print(f"{row['rule']}: {row['total_btc']:.2f} BTC deposited, "
              f"{row['paid24_btc']:.2f} BTC paid by month 24")


if __name__ == "__main__":
    main()
