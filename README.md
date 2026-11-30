# U.S. Private Credit Conditions Monitor

A static dashboard that tracks the conditions that drive and stress private credit. A scheduled GitHub Actions job pulls data from the FRED API and official Federal Reserve and SEC feeds, writes `site/data.json`, and redeploys the page to GitHub Pages.

## Files

| File | Purpose |
|---|---|
| `fetch_data.py` | Fetches 6 FRED series and 3 news feeds, writes `site/data.json` |
| `site/index.html` | The dashboard (Chart.js, reads `data.json`) |
| `.github/workflows/refresh.yml` | Weekday schedule, manual button, and deploy |
| `PROMPT.md` | The prompt for your submission |
| `VERIFICATION.md` | Template for your data checks and refresh evidence |

## Setup (about 15 minutes)

1. **Get a FRED API key** (free): create an account at fred.stlouisfed.org, then request a key under My Account.
2. **Create a public GitHub repository** and upload everything in this folder, keeping the structure (including the hidden `.github` folder).
3. **Add the key as a secret:** repo Settings, Secrets and variables, Actions, New repository secret. Name it `FRED_API_KEY`. Do not paste the key into any file.
4. **Turn on Pages:** Settings, Pages, Source: **GitHub Actions**.
5. **Run it once:** Actions tab, "Refresh data and deploy", Run workflow. When it goes green, the Pages URL appears in the deploy step.

## Test locally first (optional)

```bash
export FRED_API_KEY=your_key_here     # Windows PowerShell: $env:FRED_API_KEY="your_key_here"
python fetch_data.py
cd site && python -m http.server 8000   # open http://localhost:8000
```

Opening `index.html` by double-click will not work, because browsers block `fetch` on `file://` pages.

## How refresh works

- Runs weekdays at 12:30 UTC and on demand. Edit the `cron` line in the workflow to change it.
- If any FRED series fails, the run fails (red) and the old `data.json` stays in place. News feeds are best-effort and never fail the run.
- "Last successful refresh" comes from `generated_at_utc`. "Latest observation" comes from each series' own newest data point. They are shown separately on purpose: a refresh can succeed and bring no new data.

## Known limits

- GitHub may start scheduled runs a few minutes late, and pauses scheduled workflows after 60 days of repository inactivity.
- FRED limits ICE BofA series to roughly the last three years of history.
- Series IDs and original-source URLs in `fetch_data.py` should be confirmed against the FRED and publisher pages (this is part of your verification step).
- To add a Treasury/FSOC feed, confirm the feed URL in a browser first, then add it to `NEWS_FEEDS`.
