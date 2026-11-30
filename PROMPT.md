# Prompt used to build the dashboard

> Edit this so it matches what you actually asked your AI tool. Instructors want the real instructions, including any follow-ups you gave.

I want to monitor the U.S. economy, with a focus on **private credit market conditions and major stories affecting the market**. Build a dashboard that answers one question: *Are conditions that drive or stress private credit getting better or worse?*

**Data (6 indicators, primary sources only, via the FRED API):**
1. SOFR (`SOFR`), daily, percent. Base rate for floating-rate private loans.
2. ICE BofA US High Yield OAS (`BAMLH0A0HYM2`), daily, percentage points.
3. ICE BofA BBB US Corporate OAS (`BAMLC0A4CBBB`), daily, percentage points.
4. Fed Senior Loan Officer Survey, net percent of banks tightening C&I standards for large and mid-sized firms (`DRTSCILM`), quarterly.
5. Delinquency rate on business loans, all commercial banks (`DRBLACBS`), quarterly, percent.
6. Chicago Fed National Financial Conditions Index (`NFCI`), weekly.

Also add a news panel using official Federal Reserve and SEC press-release RSS feeds. Label it as context, separate from the charts.

**For every chart, display:** units, data frequency, source, latest observation date, and any transformation (use none: show levels as published). State that no exchange rates are used. Sample period starts in 2019 for pre-COVID context. Provide 1Y / 3Y / 5Y / Max range buttons.

**Automation:**
- A Python script reads the FRED key from the `FRED_API_KEY` environment variable (never hardcode it), fetches all series, and writes `site/data.json`.
- If any series fails, exit with an error and keep the old data.
- A GitHub Actions workflow runs the script every weekday and on manual trigger, commits `data.json`, and deploys `site/` to GitHub Pages.
- The page must show **last successful refresh** (date and time) separately from **latest observation date**, and flag any series that is later than its release schedule suggests.

**Design:** static HTML with Chart.js, no build step, readable on mobile, works in light and dark mode.

**Verification:** give me a template to record, for each series, one observation checked against its original source, plus how to capture a screenshot of a successful workflow run.
