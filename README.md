# Bitcoin Treasure Hunt

**Time-Dependent Revenue Sharing for Legacy Bitcoin Claims**

Hung-Nghiep Tran · Discussion draft 0.4 · 21 December 2026

[Read the three-page white paper (PDF)](Bitcoin-Treasure-Hunt-White-Paper-v0.4.pdf) · [LaTeX source](whitepaper.tex)

Suppose a post-quantum migration leaves some outputs for which the community still permits a claim, even though a valid signature alone cannot settle a dispute over prior ownership. How much should go to the claimant, and how much should fund future miners?

## One share for the claimant

During grace, owners can migrate without a special deduction. A permanent freeze afterward could exclude a returning owner. Full redemption could give someone else the entire amount. For outputs that remain eligible after other recovery procedures, the proposal starts at full value and gradually increases the share set aside for future miners.

**One share for the claimant. One more share for the reserve each period.**

Every eligible claim follows the same clock. For a claim confirmed $t$ blocks after activation, the claimant allowance is $T/(T+t)$ of the redeemed value, including the ordinary fee. The balance enters the reserve. The parameter $T$ is the number of blocks until equal division.

| Time elapsed | Claimant allowance | Reserve deposit |
|---|---:|---:|
| Activation | 100% | 0% |
| One period | 1/2 | 1/2 |
| Two periods | 1/3 | 2/3 |
| Three periods | 1/4 | 3/4 |
| Four periods | 1/5 | 4/5 |

These are points on a curve that changes every block. An unredeemed balance keeps the original clock. An unspent output adds nothing to the reserve.

![One share for the claimant, one additional reserve share per period.](figures/sharing.png)

## Why this curve?

The ratio of the reserve deposit to the claimant allowance rises by one each period. That simple rule produces a hyperbola. Compared with exponential decay at the same half-share time, the allowance falls faster at first and retains more value much later. At ten periods the hyperbola still allows 9.09% and the exponential allows about 0.10%. Fees and rounding can still make a small claim uneconomic.

## Who gains from early confirmation?

Two separate claims are worth 120,000 satoshis each. One confirms at activation and the other at two periods. Each pays 1,000 satoshis in fees. All amounts below are in satoshis.

| Claimant share | Net at activation | Net at two periods | Total to reserve |
|---|---:|---:|---:|
| Fixed 25% | 29,000 | 29,000 | 180,000 |
| **Hyperbolic** | **119,000** | **39,000** | **80,000** |
| Fixed two thirds | 79,000 | 79,000 | 80,000 |

The quarter share assumes the full PWLR ceiling and compares only the split. The two-thirds share was chosen in hindsight to match total deposits. An heir whose claim confirms after two periods receives **10,000 more** than under the quarter share and **40,000 less** than under the matched split.

If two people claim the same output, the formula cannot decide who should prevail. Even owners of separate outputs who are ready at the same time may face different waits. For a claim worth $V$, waiting one block from activation costs $V/(T+1)$ before rounding. An extra fee of that amount for earlier confirmation absorbs the entire advantage.

## When would a fixed share be better?

If claim dates and values stay the same, a fixed split calibrated to the same total deposits collects at least as much by every date. In the example, it collects 40,000 at activation while the hyperbola collects zero. The case for a declining share depends on how rewards affect participation and how much the community values early settlement.

A reserve spreads deposits over future blocks. For example, the later hyperbolic claim in the table deposits 80,000 satoshis. Starting with an empty reserve and releasing 1% of each block’s opening balance would pay the next miner 800 satoshis. A pool can receive subsequent payments even if another pool confirmed the claim.

The [companion paper and supplement](https://github.com/tranhungnghiep/robust-reward-scheduling/blob/main/Robust-Reward-Scheduling-v24.pdf) derive the sharing rule and its limits. The [research repository](https://github.com/tranhungnghiep/robust-reward-scheduling) contains the optimization algorithms, sensitivity analyses and independent numerical checks.

## Reproduce the examples

Run `make all` from this directory with Python 3.10 or later. The examples and tests use the standard library and bundled data. The calculations work offline.

| Example | Inspect the results |
|---|---|
| Gross allowances for three rules | [Table 1](results/shares.csv) |
| Two claims of 120,000 satoshis | [Table 2](results/claims.csv) |
| Fee budget as confirmation is delayed | [Wallet example](results/wallet.csv) |
| Timing of miner payments under matched deposits | [54 replay scenarios](results/replay.csv) |

In the baseline replay, a constant share pays about 5,377 BTC by month 24 and the hyperbola pays 1,772 BTC. Both collect about 33,142 BTC in total. These are hypothetical payments based on historical weights. See [data and limitations](data/SOURCES.md).

Run `make pdf` to build the three-page discussion paper with latexmk and TeX Live, using the included vector figure. To regenerate the figure, install the packages in requirements-figure.txt and Poppler, then run `make figure`. The optional `make fetch` downloads the complete four-column source table and HTML for inspection.

## Questions for discussion

1. Which claims, if any, should remain eligible after stronger recovery procedures?
2. What should a wallet do if the allowance falls below the signed payment before confirmation?
3. With the same block limits, how much of the early reward goes to fees? Which rule leaves prior owners more after fees, counting those who receive nothing?
4. Would a miner benefit from delaying a claim? How should future blocks release the reserve?

This is an economic proposal for discussion. It has no activation date or recommended parameter values. It grants no authority to spend anyone else's funds.

## Related proposals

- [BIP 361](https://bips.dev/361/) discusses a migration and rescue process.
- [Proof-of-Decay](https://delvingbitcoin.org/t/a-novel-post-quantum-approach-proof-of-decay-cryptographic-half-life-for-unmigrated-dormant-utxos/2970) proposes a declining entitlement with an option to redirect the difference to miners.
- [PWLR v0.16.0](https://github.com/dlite-hub/bips/blob/ab9fcf95b33c38c5008719c69905a7c72442f074/bip-pwlr.md) caps the claimant allowance at one quarter and describes a separate transaction for reserve payouts. The hyperbola reaches that allowance at three periods. Its timing rule leaves eligibility and throughput as separate decisions.

## Rights

The [MIT license](LICENSE) covers software and build scripts. The white paper, its LaTeX source, its illustrations, the explanatory text and original numerical results are available under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Credit Hung-Nghiep Tran (2026), name the work and version, link the license and identify any changes. See [data attribution](data/SOURCES.md) for the third-party observations. The research article and supplement have separate terms.
