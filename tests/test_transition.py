"""Independent checks of the whitepaper-v05 research calculations. Standard library only."""
import itertools as it
from fractions import Fraction as F
from math import exp, fsum, isclose, log
from random import Random
import unittest

import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
import transition as s


def table(name):
    return s.read_csv(s.OUT / (name + ".csv"))


class BlockChecks(unittest.TestCase):
    def test_maximum_is_attainable(self):
        for a,T,C in it.product(range(1,6),range(1,11),range(40)):
            for t in range(4*T+1):
                self.assertEqual(s.max_extra(C,t,T,a),
                    max(v*T//(a*T+t)-v//4 for v in range(C+1)))

    def test_ledger_all_small_paths(self):
        count = 0
        for K,T,floor in it.product((1,2,3,7),(1,2),(0,4,8)):
            for vs in it.product((0,1,3,4,5), repeat=5):
                P = Q = S = U = bound = 0
                for t,v in enumerate(vs):
                    # Cumulative accounting without updating a balance variable.
                    P = ((K-1)*P+S)//K
                    Q = ((K-1)*Q+U)//K
                    S += v-s.gross(v,t,T,1,floor)
                    U += v-v//4
                    bound += s.max_extra(5,t,T)
                    self.assertLessEqual(Q-P, bound)
                    self.assertLessEqual(U-S, bound)
                    self.assertLessEqual(U-Q-S+P,K*s.max_extra(5,0,T))
                    if floor == 4:
                        self.assertTrue(0 <= Q-P <= U-S)
                count += 1
        self.assertEqual(count,75000)

    def test_prefix_propagation(self):
        # Exhaust all pairs of small deposit series, including multiple crossings.
        for K in (1,2,5):
            traces = []
            for deposits in it.product(range(3), repeat=4):
                B = 0
                Ds,Ps = [0],[0]
                for d in deposits:
                    m = B//K
                    B += d-m
                    Ds.append(Ds[-1]+d)
                    Ps.append(Ps[-1]+m)
                traces.append((Ds,Ps))
            for (d,p),(e,q) in it.product(traces,repeat=2):
                hi,lo = 0,0
                for j in range(len(p)):
                    self.assertTrue(lo <= p[j]-q[j] <= hi)
                    hi,lo = max(hi,d[j]-e[j]),min(lo,d[j]-e[j])

    def test_release_and_quarter_parity_independently(self):
        for row in table("blocks"):
            if row["case"] not in ("basic","floor25","shift1","shift3"):
                continue
            T,c,K,f,N = [int(row[k]) for k in ("T","c","K","floor_den","n_end")]
            P = Q = S = U = peak = top = 0
            hD = hP = None
            for t in range(N):
                P = ((K-1)*P+S)//K
                Q = ((K-1)*Q+U)//K
                den = T*(1+c)+t
                # Alternative formula via rounded-up deposit.
                S += min((s.COIN*(den-T)+den-1)//den, s.COIN-s.COIN//f if f else s.COIN)
                U += 75000000
                peak = max(peak,U-S)
                top = max(top,U-Q-S+P)
                if peak and S >= U and not hD:
                    hD = t+1
                if peak and t and P >= Q and not hP:
                    hP = t+1
            self.assertEqual(s.btc(peak),row["saturated_max_gap_btc"])
            self.assertEqual(s.btc(top),row["combined_max_adv_btc"])
            self.assertEqual(str(hD or ""),row["first_D_parity_n"])
            self.assertEqual(str(hP or ""),row["first_P_parity_n"])

    def test_budgets_and_cliffs(self):
        for row in table("budgets"):
            self.assertLessEqual(float(row["peak_btc"]),10000)
            self.assertGreater(float(row["next_T_peak_btc"]),10000)
        for row in table("wallet"):
            v,T,h,f,d,y,last = map(int, list(row.values())[:7])
            self.assertEqual(v,d+y+f)
            self.assertGreaterEqual(last,h)
            self.assertLessEqual((v-d)*(T+last),v*T)
            self.assertGreater((v-d)*(T+last+1),v*T)
            self.assertGreater((v-d+1)*(T+h),v*T)
        self.assertEqual([r["deposits_both"] for r in table("two_dates")],
                         ["156000","156000","180000","156000"])


class FlowChecks(unittest.TestCase):
    def test_independent_monthly_replay(self):
        names = ("total_btc","deposit24_btc","paid24_btc","last_share")
        key = lambda row: (row["profile"],int(row["T"]),float(row["phase"]),row["rule"])
        by_key = {key(row):row for row in table("monthly")}
        ref = s.read_csv(s.ROOT / "results/replay.csv")
        self.assertEqual(len(ref),54)
        for orig in ref:
            row = by_key[key(orig)]
            for col in names:
                self.assertTrue(isclose(float(orig[col]),float(row[col]),rel_tol=2.e-10))
        self.assertAlmostEqual(float(by_key[("historical",12,.5,"shift.5")]["paid24_btc"]),
                               3553.18274394191,places=7)

    def test_tables_and_reserve(self):
        rows = table("claims")
        self.assertEqual([int(r["total_deposits"]) for r in rows], [180000,90000,90000,90000])
        self.assertEqual([int(r["paid_through_second"]) for r in rows], [24849,0,8093,12284])
        for row in rows:
            self.assertEqual(sum(int(row[k]) for k in ("first_net","second_net","total_deposits"))+2000,240000)
        for row in table("policy"):
            self.assertLessEqual(float(row["peak_btc"]),int(row["budget_btc"]))
            self.assertGreater(float(row["next_peak_btc"]),int(row["budget_btc"]))

    def test_response_integration(self):
        for row in table("response"):
            if row["rule"] == "basic" and row["horizon_T"]=="3":
                u,gamma = float(row["baseline"]),float(row["gamma"])
                self.assertAlmostEqual(float(row["deposit_ratio_to_fixed_q"]),s.response_ratio(u,gamma),places=7)
        for row in table("demand"):
            if row["max_baseline_for_parity"]!="none":
                u = float(row["max_baseline_for_parity"])
                self.assertAlmostEqual(s.response_ratio(u,float(row["gamma"])),1,places=7)

    def test_rotation_hold_fixed(self):
        rows = table("rotations")
        grid = [r for r in rows if r["design"]=="grid_uniform"]
        self.assertEqual(len(grid),96)
        self.assertEqual(len(set(r["scale_months"] for r in grid)),1)
        self.assertAlmostEqual(fsum(float(r["delta_deposit"]) for r in grid),0,places=6)
        self.assertEqual(sum(int(r["feasible_on_path"]) for r in grid),68)
        for r in rows:
            self.assertGreaterEqual(float(r["min_prefix_delta_paid"])+1e-7,min(0,float(r["delta_deposit"])))

    def test_owner_formula(self):
        # All subsets of equal-size units. The observations contain ties.
        tests = 0
        for n in range(2,7):
            for seq in it.combinations_with_replacement((0,1,2,3),n):
                v = [F(x,3) for x in reversed(seq)]
                for k in range(n+1):
                    sums = [sum(a) for a in it.combinations(v,k)]
                    low,high = s.range_at([1]*n,v,k/n)
                    self.assertAlmostEqual(low,float(min(sums)))
                    self.assertAlmostEqual(high,float(max(sums)))
                    tests += 1
        self.assertGreater(tests,1000)

    def test_class_with_floor(self):
        # Rates of growth of reciprocal share per unit time are monotone
        # on the part of each alternative above q. Include irregular x, t.
        rng = Random(1414)
        for k in range(1000):
            t = sorted(rng.sample(range(1,201),rng.randrange(3,18)))
            x = [rng.randint(1,100) for _ in t]
            q = rng.choice((.1,.25,.4))
            shape = rng.choice(("exp","power","piece"))
            g = sorted(rng.random()*.045 for _ in t)
            if shape=="exp":
                r = [max(q,exp(-d/80)) for d in t]
            elif shape=="power":
                r = [max(q,1/(1+(d/95)**2)) for d in t]
            else:
                r = [max(q,1/(1+d*w)) for d,w in zip(t,g)]
            fn = lambda T: [max(q,T/(T+d)) for d in t]
            budget = fsum(v*a for v,a in zip(x,r))
            h = fn(s.cal_time(x,budget,fn))
            aa,bb = s.history(x,h),s.history(x,r)
            self.assertAlmostEqual(aa[-1][0],bb[-1][0],places=7)
            for i,(a,b) in enumerate(zip(aa,bb)):
                self.assertTrue(a[0]+1e-7>=b[0] and a[1]+1e-7>=b[1])
                p = sum(x[i+1:])/sum(x)
                # Reserve advantage through i equals worst group gain at complementary mass.
                self.assertAlmostEqual(a[0]-b[0], s.range_at(x,h,p)[0]-s.range_at(x,r,p)[0], places=7)

    def test_floor_at_six_periods(self):
        # Independently integrate the early and late halves by the midpoint rule.
        row = next(r for r in table("uniform") if r["horizon_T"] == "6")
        tau = float(row["scale_ratio"])
        n = 60000
        def averages(fn):
            return [fsum(fn(a+3*(i+.5)/n) for i in range(n))/n for a in (0,3)]
        early, late = averages(lambda x: 1/(1+x))
        first, last = averages(lambda x: max(.25,tau/(tau+x)))
        self.assertAlmostEqual(first+last,early+late,places=8)
        self.assertEqual([round(100*x,2) for x in (early,late,first,last)],
                         [46.21,18.65,39.86,25.00])

    def test_limits(self):
        # A smooth concave reciprocal is deliberately outside the theorem.
        t = [1,2,3,4]
        x = [1]*4
        r = [1/(1+log(1+d)) for d in t]
        shape = lambda T: [max(.25,T/(T+d)) for d in t]
        h = shape(s.cal_time(x,fsum(r),shape))
        self.assertLess(r[0],h[0])
        self.assertGreater(r[-1],h[-1])
        # Gross rates after rounding need not be monotone in time for unequal v.
        # A fixed 1/4 split has gross 0 for v=3 but 1 for v=4.
        self.assertEqual([v//4 for v in (3,4)],[0,1])
        # At 10T, a continuous uniform path has mean allowance below the floor.
        self.assertLess(log(11),10/4)


if __name__ == "__main__":
    unittest.main(verbosity=2)
