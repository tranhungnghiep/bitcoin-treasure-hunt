# Bitcoin Treasure Hunt

**A Time-Based Split Between Legacy Claimants and Future Miners**

Hung-Nghiep Tran · [thnsci@gmail.com](mailto:thnsci@gmail.com) · Discussion draft v0.5 · 24 December 2026

[White paper · 4 pages](Bitcoin-Treasure-Hunt-White-Paper-v0.5.pdf) · [Technical notes · 7 pages](Bitcoin-Treasure-Hunt-Technical-Notes-v0.5.pdf) · [Offline calculator](index.html) · [Results guide](results/README.md)

This proposal applies only to **dormant coins left vulnerable after a future Bitcoin migration** to post-quantum signatures. For these coins, the old spending rules might no longer distinguish a returning owner from another claimant. Age alone never makes a coin eligible.

Migration and owner rescue under [draft BIP 361](https://bips.dev/361/) fall outside the split. Untouched coins contribute nothing.

## Time to migrate. One share for the claimant. One more share for the reserve each period.

During the grace period, owners can migrate without a reserve deposit. The first block after grace sets $t=0$ for all eligible redemptions. At block offset $t$, the claimant can use up to **$T/(T+t)$** of the redemption, including the fee. The split is even at $T$ blocks. The reserve pays miners over many future blocks.

![During grace, an owner can migrate all 120,000 sat including the fee. At the first block after grace, an eligible claimant has the same gross allowance. After one, two and three periods the claimant allowance including fees is 60,000, 40,000 and 30,000 sat respectively. The balance enters the reserve.](figures/rule.png)

## Who pays for a gradual transition?

[PWLR v0.16.0](https://github.com/dlite-hub/bips/blob/ab9fcf95b33c38c5008719c69905a7c72442f074/bip-pwlr.md) proposes a 25% ceiling for eligible pay-to-public-key outputs. Our rule allows the full redeemed amount less fees in the first block after grace, even for a competing claimant. It reaches 25% after three periods.

![Blue shows the grace period, whose length is independent of T. After grace the orange claimant share, including fees, and the green reserve share sum to 100%. The orange curve crosses the dashed 25% PWLR line at 3T and reaches 9.09% at 10T.](figures/curve.png)

At each block after grace, the orange and green shares add up to 100%. At $T$, each gets half. At $3T$, the claimant gets 25% including the fee and the reserve gets 75%. The dashed line marks the fixed PWLR benchmark.

[Two redemptions](results/v05/claims.csv) show who benefits relative to a delayed cutoff.

![At one third of a period, 120,000 sat yields 89,000 for the claimant, 1,000 for the miner and 30,000 for the reserve. The next miner gets 14 sat.](figures/reserve.png)

At a cap of 1 BTC per block, a maximum deposit shortfall of 5,000 BTC against the fixed quarter permits **7,857 blocks per period**. This [illustrative limit](results/v05/policy.csv) assumes identical redemptions and full use of both allowances. A 25% floor preserves this peak and prevents later catch-up.

Which claims should qualify? How much funding should the reserve forgo? Should the decline stop at a floor?

## Try it offline

Open `index.html` locally. Choose **Play timeline** to follow the split from grace to $10T$, or drag the marker on the chart. Compare **Grace** with **First block**. Both allow the full amount including the fee, but the first is owner migration and the second is an eligible redemption. The duration of grace is independent of $T$. The reserve simulation starts at the first block after grace.

**Two claims** reproduces Table 1's hyperbolic row. Choose **5,000 BTC limit** for Table 2, then increase the period by one block to exceed the limit.

Run `make all` with Python 3.10+ and the standard library. Optional targets are `make test-calculator` with Node.js, `make pdf` with TeX Live and latexmk, and `make figure` with TeX Live, latexmk and Poppler. Only `make fetch` accesses the network to audit the [historical weights](data/SOURCES.md).

[Research preprint v41](https://github.com/tranhungnghiep/robust-reward-scheduling/blob/76ed6de5e347fe868ee16b65e5e011dc5d5c5f64/Robust-Reward-Scheduling-v41.pdf) studies the general scheduling problem. No activation date or spending authority is implied.

## Rights

[MIT](LICENSE) covers software and build scripts. [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) covers the white paper, technical notes, LaTeX, illustrations, explanatory text and original results. Credit Hung-Nghiep Tran (2026), identify the version and changes, and link the license. The historical data and research article have separate terms.
