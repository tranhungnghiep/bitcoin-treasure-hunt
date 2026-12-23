"""Bitcoin Treasure Hunt v0.5. Accounting on assumed eligible redemptions.

Run python3 -B src/transition.py to regenerate results/v05/.
All block accounting uses integer satoshis. The separate monthly replay is real-valued.
"""
import csv
from decimal import Decimal
from hashlib import sha256
from math import fsum, log, log1p
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OUT = ROOT / "results/v05"
COIN = 10**8
T0 = 52560
K0 = 2016
W0 = 3 * T0
DIGEST = "c689ffc7cb4b6178cc87b47bde4e6bd974651cd1e37c66a44d23b4242b0aa6a9"


def write(name, rows):
    rows = list(rows)
    OUT.mkdir(exist_ok=True, parents=True)
    with (OUT / (name + ".csv")).open("w", newline="", encoding="utf-8") as stream:
        wr = csv.DictWriter(stream, list(rows[0]), lineterminator="\n")
        wr.writeheader()
        wr.writerows(rows)
    print(name, len(rows))


def btc(sats):
    return format(Decimal(sats) / COIN, ".8f")


def gross(v, t, T=T0, a=1, floor_den=0):
    """a = 1+c is a positive integer. floor_den=0 means no floor."""
    g = (v * T) // (a * T + t)
    return max(g, v // floor_den) if floor_den else g


def max_extra(C, t, T=T0, a=1):
    """Exact maximum over 0..C of gross minus the fixed quarter, per block."""
    if a * T + t >= 4 * T:
        return 0
    v = C - (C + 1) % 4
    at_cap = gross(C, t, T, a) - C // 4
    if v < 0:
        return at_cap
    return max(at_cap, gross(v, t, T, a) - v // 4)


def ceiling_cost(T, a=1, C=COIN):
    return sum(max_extra(C, t, T, a) for t in range(max(0, (4-a) * T)))


def max_T(budget, a=1, C=COIN):
    """Largest integer T in the constant-C envelope with budget in satoshis."""
    if a not in (1, 2, 3) or C < 4 or budget < 0:
        raise ValueError("use a=1,2,3, C>=4 and a nonnegative budget")
    lo, hi = 0, 1
    while ceiling_cost(hi, a, C) <= budget:
        lo, hi = hi, 2 * hi
    while lo + 1 < hi:
        mid = (lo + hi) // 2
        if ceiling_cost(mid, a, C) <= budget:
            lo = mid
        else:
            hi = mid
    return lo


def run_block_case(name, T=T0, a=1, floor_den=0, K=K0, n_end=10*T0):
    """Saturated stress, 1 BTC per block. n counts blocks, t=n-1."""
    assert n_end < 1_000_000  # no PWLR cap step on these stress paths
    C = COIN
    Bq = B = Pq = P = Dq = D = 0
    peak_D = peak_L = peak_B = nD = nL = nB = 0
    parity_D = parity_P = None
    W = max(0, (4-a)*T)
    sharp_D = ceiling_cost(T, a, C)
    # Upper envelope for all common paths subject to the same per-block ceiling.
    upper = peak_upper = 0
    snapshots = []
    points = {1, 6, 144, K, T, 2*T, 3*T, W, 4*T, 6*T, n_end, T0, 3*T0}
    for t in range(n_end):
        n = t + 1
        g = gross(C, t, T, a, floor_den)
        d, dq = C - g, C - C // 4
        m, mq = B // K, Bq // K
        P, Pq = P + m, Pq + mq
        B, Bq = B - m + d, Bq - mq + dq
        D, Dq = D + d, Dq + dq
        e, L, Z = Dq - D, Pq - P, Bq - B
        if t < W:
            upper = upper - upper // K + max_extra(C, t, T, a)
            peak_upper = max(peak_upper, upper)
        else:
            upper -= upper // K
        assert Z == e - L and Z <= upper and B + P == D
        assert e <= sharp_D and L <= sharp_D and g + m <= C
        if floor_den == 4:
            assert 0 <= L <= e and m <= mq
        if e > peak_D:
            peak_D, nD = e, n
        if L > peak_L:
            peak_L, nL = L, n
        if Z > peak_B:
            peak_B, nB = Z, n
        if peak_D > 0 and e <= 0 and parity_D is None:
            parity_D = n
        if peak_L > 0 and L <= 0 and parity_P is None:
            parity_P = n
        if n in points:
            snapshots.append(dict(case=name, n=n, time_T=round(n/T, 6),
                deposits_btc=btc(D), reserve_paid_btc=btc(P), balance_btc=btc(B),
                gross_adv_btc=btc(e), release_gap_btc=btc(L), combined_adv_btc=btc(Z),
                fee_fraction_for_miner_parity=round(L/e, 9) if e > 0 and n <= W else ""))
    summary = dict(case=name, T=T, c=a-1, floor_den=floor_den, K=K, n_end=n_end,
                   quarter_t=W, saturated_max_gap_btc=btc(peak_D), n_at_max=nD,
                   sharp_max_gap_btc=btc(sharp_D), release_max_gap_btc=btc(peak_L),
                   n_max_release_gap=nL, combined_max_adv_btc=btc(peak_B),
                   n_max_combined=nB, combined_upper_btc=btc(peak_upper),
                   first_D_parity_n=parity_D or "", first_P_parity_n=parity_P or "",
                   end_D_gap_btc=btc(e), end_P_gap_btc=btc(L))
    return summary, snapshots


def policy_at_budget():
    for a in (1, 2, 3):
        T = max_T(10000 * COIN, a)
        assert (4-a)*(T+1) < 1_000_000
        yield dict(budget_btc=10000, c=a-1, max_T=T, last_t_at_or_above_quarter=(4-a)*T,
                   peak_btc=btc(ceiling_cost(T,a)), next_T_peak_btc=btc(ceiling_cost(T+1,a)))


def equal_window():
    """Continuous normalized area, identical endpoint q at W. No floors inside."""
    for a in (1, 1.5, 2, 3):
        s, q = 1/a, .25
        for shape, area, initial_loss in [
            ("hyperbola", log(4/a)/(4-a)-q, (4-a)*s*s),
            ("exp", (s-q)/log(s/q)-q, s*log(s/q)),
            ("linear", (s-q)/2, s-q)
        ]:
            yield dict(c=a-1, rule=shape, initial_share=s, final_share=q,
                       premium_per_CW=round(area,12), initial_slope_abs_times_W=round(initial_loss,12),
                       max_quarter_utilization=round(1-area/(1-q),12),
                       area_at_reference_CW_btc=round(area*W0,6))


def owner_bounds():
    """Two equal-size groups. The ordering is the only change within each row."""
    N = 6*T0
    for name, a, floor_den in (("basic",1,0), ("floor25",1,4), ("floor12.5",1,8),
                               ("shift1",2,0), ("shift3",4,0), ("fixed25",0,0)):
        g = [gross(COIN, t, T0, a, floor_den) if a else COIN//4 for t in range(N)]
        d = N * COIN - sum(g)
        for p in (.1, .5, .75, .9):
            n = round(N*p)
            first, last = sum(g[:n]), sum(g[-n:])
            yield dict(case=name, blocks=N, owner_value_share=p, owner_value_btc=n,
                       worst_gross=round(last/(n*COIN),9), best_gross=round(first/(n*COIN),9),
                       random_mean=round(sum(g)/(N*COIN),9), total_deposit_btc=btc(d),
                       worst_gain_vs_q_btc=btc(last-n*(COIN//4)),
                       best_gain_vs_q_btc=btc(first-n*(COIN//4)))


def wallet_windows():
    """The least deposit satisfying the split test on every date 0..h."""
    for value, T, fee in [(120000, 990, 1000), (120000, T0, 1000), (COIN, T0, 1000)]:
        for h in (0, 1, 6, 9, 144, 2016):
            allowance = gross(value, h, T)
            # Last integer date at which that exact allowance fits.
            last = value*T//allowance - T
            yield dict(value_sat=value,T=T,delay=h,fee_sat=fee,
                       fixed_deposit_sat=value-allowance, net_sat=allowance-fee,
                       last_valid_t_by_split=last, room_for_fee_if_keep_original_output=allowance-(value-fee))


def batches():
    """Small upper bounds for a multi-slice redemption, absent competition."""
    for T in (990, T0):
        for size in (1, 50, 1000):
            for t in (0, T, 3*T):
                for f in (0,4):
                    g = sum(gross(COIN, t+i, T, 1, f) for i in range(size))
                    yield dict(T=T, size_btc=size, start_t=t, floor_den=f,
                               allowed_btc=btc(g), withheld_btc=btc(size * COIN - g),
                               extra_due_to_queue_btc=btc(size*gross(COIN, t,T,1,f)-g))


def clocks():
    """Compare hypothetical block and cumulative-value clocks at two occupancies."""
    for stride in (1, 4):
        for offset in (0, 5*T0):
            for aclock in ("height", "volume"):
                n = W0
                g = sum(gross(COIN, offset+stride*i if aclock == "height" else i)
                        for i in range(n))
                yield dict(clock=aclock, start_t=offset, interval=stride,
                           value_btc=n, first_share=round(gross(COIN, offset if aclock=="height" else 0)/COIN,9),
                           allowed_btc=btc(g), gap_to_q_btc=btc(g-n*COIN//4))


def response_scenarios():
    """Illustrative current-date response, no backlog, no inference on human behavior."""
    for baseline in (.25,.5,.75,1):
        for gamma in (0,.5,1,2):
            for rule in ("fixed25","basic","floor25"):
                shares = [1/(1+(i+.5)/T0) for i in range(6*T0)]
                if rule == "fixed25":
                    shares = [.25]*len(shares)
                if rule == "floor25":
                    shares = [max(x,.25) for x in shares]
                volume = [min(1,baseline*(4*x)**gamma) for x in shares]
                for n in (W0,2*W0):
                    R = fsum(volume[:n])
                    D = fsum((1-x)*v for x,v in zip(shares[:n],volume))
                    Dq = .75*baseline*n
                    yield dict(rule=rule, baseline=baseline, gamma=gamma, horizon_T=n//T0,
                               volume_per_capacity=round(R/n,9), deposit_per_capacity=round(D/n,9),
                               deposit_ratio_to_fixed_q=round(D/Dq,9),
                               volume_ratio_to_fixed_q=round(R/(baseline*n),9))


def response_ratio(u, gamma):
    """Continuous integral over the first 3T with y/C=min(1,u*(4r)^gamma)."""
    if not (0 < u <= 1 and gamma >= 0):
        raise ValueError("baseline in (0,1], gamma>=0")
    b = 1 if gamma == 0 else max(1.,4*u**(1/gamma))
    def I(p):
        return log(4/b) if p == 0 else (4**p-b**p)/p
    return ((b-1)-log(b) + u*4**gamma*(I(1-gamma)-I(-gamma))) / (2.25*u)


def demand_boundaries():
    for gamma in (0,.5,.75,1,1.5,2,4):
        loose = response_ratio(.1*4**(-gamma),gamma)
        lo,hi = 0.,1.
        if loose >= 1.0:
            for _ in range(70):
                mid = (lo+hi)/2
                if response_ratio(mid,gamma) >= 1:
                    lo = mid
                else:
                    hi = mid
        yield dict(gamma=gamma,ratio_no_saturation=round(loose,9),
                   ratio_baseline_half=round(response_ratio(.5,gamma),9),
                   max_baseline_for_parity=round(lo,9) if lo else "none")


def read_csv(path):
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def weights():
    path = ROOT / "data/p2pk_monthly.csv"
    assert sha256(path.read_bytes()).hexdigest() == DIGEST
    records = read_csv(path)
    assert len(records) == 96 and records[0]["month"]=="2018-01" and records[-1]["month"]=="2025-12"
    x = [float(row["spent_btc"]) for row in records]
    assert abs(fsum(x)-48550.2) < 1e-8
    return x


def history(x, shares, k=12):
    # All values in BTC. Pay from the opening balance, then receive this deposit.
    b = d = p = 0.
    rows = []
    for v,r in zip(x,shares,strict=True):
        m = b/k
        d += (1-r)*v
        b += (1-r)*v-m
        p += m
        rows.append((d,p,b))
    return rows


def cal_time(x, target, shape):
    lo,hi = 1.e-6,1.e5
    for _ in range(85):
        mid = (lo+hi)/2
        if fsum(v*r for v,r in zip(x,shape(mid))) < target:
            lo = mid
        else:
            hi = mid
    return (lo+hi)/2


def rule_set(x,t,T):
    h = lambda tau: [1/(1+u/tau) for u in t]
    e = lambda tau: [2**(-u/tau) for u in t]
    H = h(T)
    target = fsum(v*r for v,r in zip(x,H))
    q = target/fsum(x)
    L = cal_time(x,target,e)
    tau = cal_time(x,fsum(x)/4,h)
    return {"constant":([q]*len(x),None), "hyperbolic":(H,T), "exponential":(e(L),L),
            "fixed25":([.25]*len(x),None), "h_match25":(h(tau),tau),
            "floor25":([max(.25,r) for r in H],T), "floor12.5":([max(.125,r) for r in H],T),
            "shift.5":([1/(1.5+u/T) for u in t],T),
            "shift1":([1/(2+u/T) for u in t],T), "shift3":([1/(4+u/T) for u in t],T),
            "exp_same_quarter":(e(1.5*T),1.5*T)}


def monthly():
    x = weights()
    largest = set(sorted(range(len(x)),key=x.__getitem__)[-5:])
    for profile,vals in (("historical", x),("uniform",[fsum(x)/96]*96),
                         ("omit_top5",[0 if i in largest else v for i,v in enumerate(x)])):
        for T in (12,48):
            for phase in (0,.5,1):
                dates = [i+phase for i in range(96)]
                ref = history(vals,[.25]*96)
                for name,(shares,L) in rule_set(vals, dates, T).items():
                    rows = history(vals,shares)
                    gaps = [b[0]-a[0] for a,b in zip(rows,ref)]
                    yield dict(profile=profile,T=T,phase=phase,rule=name,
                               half_or_scale=L if L else "", total_btc=rows[-1][0],
                               deposit24_btc=rows[23][0],paid24_btc=rows[23][1],paid96_btc=rows[-1][1],
                               last_share=shares[-1], mean_share=1-rows[-1][0]/fsum(vals),
                               max_D_gap_btc=max([0]+gaps), end_D_gap_btc=gaps[-1])


def floor_fit_analytic():
    # Continuous service at constant rate 1 and T=1. The horizon is in units of T.
    for n in (3,4,5,6,7,8,9,10,12,16):
        ratio = (log1p(n)-n/4)/(log(4)-.75)
        yield dict(horizon_T=n,mean_gross=round(log1p(n)/n,9),
                   scale_ratio=round(ratio,9) if ratio>0 else "infeasible",
                   floor_start_T=round(3*ratio,9) if ratio>0 else "")


def fit_profiles():
    """Three calibrations and a sensitivity to calendar phase, no forecasting."""
    x = weights()
    dates = [i+.5 for i in range(96)]
    h = [12/(12+t) for t in dates]
    fl = lambda tau: [max(.25,tau/(tau+t)) for t in dates]
    u = cal_time([1]*96,fsum(h),fl)
    v = 12*(log(9)-2)/(log(4)-.75)
    for shift in range(96):
        vals = x[shift:] + x[:shift]
        target = fsum(xi*ri for xi,ri in zip(vals,h))
        feasible = target > fsum(vals)/4 + 1.e-9
        params = [("continuous_uniform",v),("grid_uniform",u),("unchanged_scale",12)]
        if feasible:
            params.append(("refit_same_path",cal_time(vals,target,fl)))
        ref = history(vals,h)
        for design,tau in params:
            shares = fl(tau)
            rows = history(vals,shares)
            dd = [b[0]-a[0] for a,b in zip(ref,rows)]
            dp = [b[1]-a[1] for a,b in zip(ref,rows)]
            if design == "refit_same_path":
                assert min(dd) >= -1e-7 and min(dp) >= -1e-7 and abs(dd[-1]) < 1e-7
            yield dict(rotation=shift,design=design,scale_months=tau,
                       feasible_on_path=int(feasible), first_share=shares[0],
                       basic_deposits=ref[-1][0],floor_deposits=rows[-1][0],
                       delta_deposit=dd[-1],min_prefix_delta_deposit=min(dd),
                       basic_paid24=ref[23][1],floor_paid24=rows[23][1],delta_paid24=dp[23],
                       min_prefix_delta_paid=min(dp),delta_paid96=dp[-1])


def range_at(x, shares, p):
    """Min/max gross for a subset of p of settled value, divisible units.

    Shares are nonincreasing in date. The subset need not be identifiable.
    """
    volume = fsum(x)
    def take(indices):
        left = p*volume
        result = 0.
        for i in indices:
            piece = min(left,x[i])
            result += piece*shares[i]
            left -= piece
            if left <= 0:
                break
        return result
    return take(reversed(range(len(x)))), take(range(len(x)))


def distribution():
    x = weights()
    t = [i+.5 for i in range(96)]
    curves = rule_set(x,t,12)
    h = curves["hyperbolic"][0]
    fl = lambda scale: [max(.25,scale/(scale+y)) for y in t]
    scale = cal_time(x,fsum(v*r for v,r in zip(x,h)),fl)
    curves["floor_match"] = (fl(scale),scale)
    curves["floor_grid"] = (fl(cal_time([1]*96,fsum(h),fl)),None)
    for name in ("hyperbolic","floor_match","constant","fixed25","floor25","floor_grid"):
        shares = curves[name][0]
        for p in (.1,.25,.5,.75,.9):
            low,hi = range_at(x,shares,p)
            yield dict(rule=name,p=p,worst_btc=round(low,6),best_btc=round(hi,6),
                       worst_fraction=round(low/(p*fsum(x)),9),best_fraction=round(hi/(p*fsum(x)),9))


def two_dates():
    # T=1100, tau=900. No intervening deposits between the two confirmations.
    v,fee = 120000,1000
    for name,gs in (("basic",[gross(v,t,1100) for t in (1100,4400)]),
                    ("floor_match",[gross(v,t,900,1,4) for t in (1100,4400)]),
                    ("fixed25",[v//4]*2),("matched35",[7*v//20]*2)):
        yield dict(rule=name, first_net=gs[0]-fee,second_net=gs[1]-fee,
                   deposit1=v-gs[0],deposit2=v-gs[1],deposits_both=2*v-sum(gs),
                   first_release=(v-gs[0])//K0)


def comparison():
    """White paper, Table 1. Gross and net figures include separate fee accounting."""
    v, fee, T = 120000, 1000, 990
    t1,t2 = T//3,T
    h1,h2 = gross(v,t1,T),gross(v,t2,T)
    matched = (h1+h2)//2
    for name,g1,g2 in [("quarter",v//4,v//4),
                       ("step",v,v//4),("basic",h1,h2),
                       ("matched",matched,matched)]:
        B = v-g1
        for _ in range(t2-t1):
            B -= B//K0
        yield dict(rule=name, T=T, first_t=t1, second_t=t2, face_sat=v, fee_each_sat=fee,
                   first_gross=g1,second_gross=g2,first_net=g1-fee,second_net=g2-fee,
                   first_deposit=v-g1,total_deposits=2*v-g1-g2,
                   next_block_release=(v-g1)//K0,paid_through_second=v-g1-B)


def budget_table():
    """Table 2. Exact constant-cap envelope. Invert numerically in a narrow bracket."""
    for budget in (1000,5000,10000,33444):
        T = int(budget/(log(4)-.75))
        while ceiling_cost(T)>budget*COIN:
            T -= 1
        while ceiling_cost(T+1)<=budget*COIN:
            T += 1
        yield dict(budget_btc=budget,max_T=T,crossing_block=3*T,
                   nominal_days=round(3*T/144,3),peak_btc=btc(ceiling_cost(T)),
                   next_peak_btc=btc(ceiling_cost(T+1)))


def build():
    cases = [("basic",T0,1,0,K0), ("floor25",T0,1,4,K0), ("floor12.5",T0,1,8,K0),
             ("shift1",T0,2,0,K0), ("shift3",T0,4,0,K0),
             ("shift1_same_window",W0//2,2,0,K0),
             ("short",990,1,0,K0), ("fast",T0,1,0,144), ("slow",T0,1,0,T0),
             ("long",210000,1,0,K0)]
    summary,snaps = [],[]
    for case in cases:
        row,detail = run_block_case(*case, n_end=max(10*T0,4*case[1]))
        summary.append(row)
        snaps.extend(detail)
    write("claims",comparison())
    write("policy",budget_table())
    write("blocks",summary)
    write("checkpoints",snaps)
    write("budgets",policy_at_budget())
    write("windows",equal_window())
    write("orders",owner_bounds())
    write("wallet",wallet_windows())
    write("batches",batches())
    write("clocks",clocks())
    write("response",response_scenarios())
    write("demand",demand_boundaries())
    write("monthly",monthly())
    write("uniform",floor_fit_analytic())
    write("rotations",fit_profiles())
    write("distribution",distribution())
    write("two_dates",two_dates())


if __name__ == "__main__":
    build()
