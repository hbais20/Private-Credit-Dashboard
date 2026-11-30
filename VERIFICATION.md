# Evidence of verification

Fill this in after your first successful workflow run. Do the checks yourself on the publisher's page; don't copy values from the dashboard.

## 1. Data checks (one observation per series, against the original source)

| Series (FRED ID) | Observation date checked | Original source page | Value at source | Value on dashboard | Match? |
|---|---|---|---|---|---|
| SOFR | | newyorkfed.org/markets/reference-rates/sofr | | | |
| BAMLH0A0HYM2 | | fred.stlouisfed.org/series/BAMLH0A0HYM2 (ICE data) | | | |
| BAMLC0A4CBBB | | fred.stlouisfed.org/series/BAMLC0A4CBBB (ICE data) | | | |
| DRTSCILM | | federalreserve.gov/data/sloos.htm | | | |
| DRBLACBS | | federalreserve.gov/releases/chargeoff/ | | | |
| NFCI | | chicagofed.org/research/data/nfci/current-data | | | |

Notes on checking:
- Compare to the precision the dashboard shows (see each chart's decimals). Rounding differences of the last digit are fine; say so.
- ICE BofA data is licensed, so the publisher does not post it freely. Checking it on the FRED series page (which credits ICE) is the practical test; say that in your write-up.
- FRED mirrors sometimes lag the publisher by a day. If values differ, record both and explain.

## 2. Successful refresh

- Workflow run URL:
- Run started (UTC):
- Result: green check / red X
- Screenshot attached: the Actions run page showing the green check, plus the "Refresh summary" table at the bottom of the run
- "Last successful refresh" shown on the dashboard after the run:
- Did any series get a new observation? (A refresh with no new data is still a success.)

## 3. Failure behavior (optional, strong evidence)

Temporarily change the secret `FRED_API_KEY` to a wrong value and run the workflow. Expected: the run fails (red), `data.json` is not changed, and the dashboard's "Last successful refresh" stays at the old time. Restore the real key afterward and run again to confirm recovery.

## 4. Known limitations

- Scheduled runs can start several minutes late and pause after 60 days of repo inactivity.
- ICE BofA series on FRED cover roughly the last three years.
- Private credit itself has no public index; these are conditions indicators, not a measure of private credit returns.
