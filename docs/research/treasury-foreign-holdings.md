# Treasury Foreign Holdings — European Debt Demand

Research extension in thegrandmaster/libre-terminal, built on samlazs/libre-terminal
(AGPL-3.0). The upstream LICENSE and NOTICE remain in place. This extension follows
the upstream Python composite-view and dashboard-generator architecture.

## Run locally

Check out the research branch in your local fork, install Libre Terminal according
to the upstream README, then start the terminal normally. Dashboard definitions
are generated on startup. If already running, use:

```sh
python scripts/launcher.py restart ui --dashboards
python scripts/tests/test_treasury_holdings.py
python scripts/launcher.py query treasury_holdings scope=europe_total metric=share --json
```

Open Rates > Treasury Foreign Holdings > European Debt Demand. The same widget
can be added elsewhere from the widget catalogue. No API key or new package is
required for TIC.

## Data

- [Current monthly Table 3](https://ticdata.treasury.gov/resource-center/data-chart-center/tic/Documents/slt_table3.txt)
  (2020 onward; latest released reporting month, no hard-coded end year).
- [Historical Table 3D](https://ticdata.treasury.gov/resource-center/data-chart-center/tic/Documents/slt3d_globl.csv)
  (2011–2019 holdings only; 2020+ observations always come from the current file).
- [Treasury source methodology and series-break notes](https://home.treasury.gov/data/treasury-international-capital-tic-system-home-page/tic-forms-instructions/securities-b-portfolio-holdings-of-us-and-foreign-securities).

Series are in USD billions (source USD millions divided by 1,000). Shares are
percent of the published worldwide foreign position, not total U.S. debt outstanding.
Europe is TIC's regional aggregate, not EU-27. The European-centre view tracks
the UK, Belgium, Ireland, Luxembourg, Switzerland and Netherlands separately.
Net sales and long-term valuation changes start in February 2023; do not impute
earlier flows or interpret holdings changes as purchases. Missing observations
remain blank, sources and reporting dates are attached to chart responses,
and the terminal's existing disk cache is used with a 12-hour TTL.

Custody and reported residency may differ from ultimate beneficial ownership.
A rise in Irish holdings is not itself proof that U.S. multinationals are the owners.
Further research should compare BEA direct investment and multinational data, TIC
annual surveys, ECB cross-border holdings, custody hubs, and Treasury issuance.
Distinguish stocks, flows, valuation changes and benchmark revisions.

## Validation

The offline tests use deliberately constructed numbers shaped like the official
files; these are not historical market data. Live end-to-end testing against a
running OpenBB terminal and the TIC network is required before merging to main.
This implementation does not alter the public upstream demo or deploy GitHub Pages.
