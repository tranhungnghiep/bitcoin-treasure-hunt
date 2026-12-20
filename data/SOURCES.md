# Replay data and attribution

## Monthly P2PK spending

The first post by [shridlock on Delving Bitcoin, topic 3199](https://delvingbitcoin.org/t/2009-a-5-year-exit-for-the-early-p2pk-coins-instead-of-a-freeze-and-p2pk-spend-stats-2018-2026/3199) reports monthly spending from pay-to-public-key inputs. The author used the pubkey category of bigquery-public-data.crypto_bitcoin.inputs and dated the source table 4 December 2026. We transcribed only the UTC month and BTC spent for the eight complete years from January 2018 through December 2025. Each value has two decimals. Grouping commas have been removed. Month labels and totals are stored as ASCII CSV with LF endings.

[The bundled file](p2pk_monthly.csv) has 96 rows totaling 48,550.20 BTC. The first column is the month, the second is the weight for that month in the replay. Rounding to hundredths can affect the sum by up to 0.48 BTC. Gross input flows can count value repeatedly and include fees, change and transfers to the same owner. This exercise measures timing under specified rules. It cannot estimate the inventory of lost bitcoin or identify ownership.

## Optional source audit

From the repository root, run `python3 src/fetch_history.py` to compare the published table with the bundled series, or `make fetch` to save the full table and the HTML as well. A saved copy works offline with `python3 src/fetch_history.py --full --html /path/to/post.html`. The program only writes to the ignored `downloads/` directory.

The source snapshot contains 107 complete months through November 2026 and a partial December row through 4 December. The four-column export retains that row's label and preserves both BTC columns and the input count. It removes numeric grouping commas. The HTML preserves the source as downloaded. Only the 96 weights used in the paper are checked against the pinned digest. Later revisions to the source may affect other rows. A mismatch fails the audit without replacing the study inputs.

[SHA256SUMS](SHA256SUMS) lists the reference hashes. Check them from the repository root with `shasum -a 256 -c data/SHA256SUMS`. We verified the source table as published. No paid query or independent blockchain scan was run.

The author credits shridlock for the monthly figures and methodology. We found no explicit open license for the source table. The project licenses do not apply to these third-party observations or to material retrieved by the optional downloader.
