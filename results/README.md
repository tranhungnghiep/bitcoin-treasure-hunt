# Reading the v0.5 results

The [white paper](../Bitcoin-Treasure-Hunt-White-Paper-v0.5.pdf) makes one proposal. The [technical notes](../Bitcoin-Treasure-Hunt-Technical-Notes-v0.5.pdf) describe the separate comparisons below. Run `make all` in the repository root to regenerate the tables offline. [transition.py](../src/transition.py) writes the 17 CSVs in [v05](v05/).

## Where to look

| Question | Files | Reading guide |
|---|---|---|
| Who gains in the two-claim example? | [claims](v05/claims.csv) | White paper Table 1 and Figure 3. At offsets 330 and 990, use T = 990, 1,000 sat in fees per claim and K = 2,016. Only the first deposit can fund payments through the second confirmation. |
| Which periods fit a limit? | [policy](v05/policy.csv), [budgets](v05/budgets.csv) | Table 2 and Notes §3. Compare the peak at the largest admissible integer T and at T + 1. The second file varies the opening share. |
| What if a claim takes longer? | [wallet](v05/wallet.csv), [batches](v05/batches.csv), [clocks](v05/clocks.csv) | Notes §1. Negative fee room means the specified net payment is infeasible. The alternative volume clock counts earlier 1 BTC slices. Only the height clock is proposed. |
| How much do order and timing matter? | [orders](v05/orders.csv), [distribution](v05/distribution.csv) | Notes §2. The first file uses equal slices over six periods. The second uses divisible monthly value. A group's share of successful redemptions is assumed. The extreme allocations bound gross receipts. |
| How much accumulates and how much gets paid? | [blocks](v05/blocks.csv), [checkpoints](v05/checkpoints.csv) | Notes §§3 and 4. Full blocks redeem 1 BTC each. The sharp deposit bound also allows smaller redemptions. Blank parity times mean there was no initial deficit or no observed catch-up. |
| Can extra volume make up the difference? | [windows](v05/windows.csv), [response](v05/response.csv), [demand](v05/demand.csv) | Notes §5. Compare shapes with a common time to 25%, then test a hypothetical response by midpoint integration and a separate closed form. |
| Can a quarter floor preserve funding? | [uniform](v05/uniform.csv), [two dates](v05/two_dates.csv) | Notes §6. Constant flow in continuous time, then an independent two-date example at offsets 1,100 and 4,400 with periods 1,100 and 900. |
| Does the choice generalize across dates? | [monthly](v05/monthly.csv), [rotations](v05/rotations.csv) | Notes §7. Use rotation zero for the displayed history. `grid_uniform` uses equal weights for calibration. `refit_same_path` uses the entire observed path and appears only when feasible. |

## Conventions

- Time `t` starts at zero. A ledger after `n` blocks includes offsets 0 through `n−1`. `T` is the basic rule's equal-division time, `K` the release divisor and `c` the initial number of reserve shares. A positive `floor_den` gives a lower bound of `1/floor_den` on the gross fraction. Zero disables the floor.
- Block arithmetic uses integer satoshis. One BTC equals 100,000,000 satoshis. `D` is cumulative deposits, `P` cumulative reserve payments, and `B = D − P` the balance. Block gaps use the fixed quarter **minus** the selected rule. A positive balance gap equals the extra gross allowance plus the change in payments. The fee fraction at parity is the payment gap divided by the extra gross allowance. It is an accounting threshold.
- The monthly replay uses divisible BTC with no block cap and pays one twelfth of the opening balance. Phase 0, 0.5 and 1 mean start, midpoint and end of month. Rotation differences use the floor rule **minus** the basic rule. All paths reuse one [historical series](../data/SOURCES.md).
- The [calculator](../index.html) isolates one redemption or a specified sequence of redemptions, independently of the monthly replay. `make test-calculator` compares the embedded JavaScript with the generated CSVs.

## Earlier examples

The files outside `v05/` retain earlier examples. [shares](shares.csv), [claims](claims.csv) and [wallet](wallet.csv) use different illustrative assumptions. The [54-row replay](replay.csv) also provides an independent implementation for regression tests. `make legacy-figure` rebuilds the earlier illustration with [its Python dependencies](../requirements-figure.txt) and Poppler.
