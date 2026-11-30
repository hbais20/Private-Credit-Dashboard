#!/usr/bin/env python3
"""Fetch indicator data from the FRED API plus official news feeds and write site/data.json.

Design rules
- The FRED API key is read from the FRED_API_KEY environment variable. Never hardcode it.
- If ANY FRED series fails, the script exits non-zero and leaves the old data.json untouched,
  so the workflow run shows red and the dashboard never claims a refresh that did not happen.
- News feeds are secondary. A failed feed is logged and skipped; it does not fail the run.
- "generated_at_utc" is the time of the last successful refresh. It is separate from each
  series' "latest_date", which is the date of the newest observation the source has published.
"""
import datetime as dt
import email.utils
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

OUT_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "site", "data.json")
SAMPLE_START = "2019-01-01"  # pre-COVID baseline through today
FRED_BASE = "https://api.stlouisfed.org/fred"
USER_AGENT = os.environ.get(
    "NEWS_USER_AGENT",
    "PrivateCreditDashboard/1.0 (university class project; see GitHub repo for contact)",
)

# Verify each original_source_url yourself; it is the page you check observations against.
SERIES = [
    {
        "id": "SOFR",
        "name": "Secured Overnight Financing Rate (SOFR)",
        "why": "Base rate on most floating-rate private loans. It sets the interest burden borrowers carry.",
        "units": "Percent, annualized",
        "frequency": "Daily",
        "source": "Federal Reserve Bank of New York, via FRED",
        "original_source_url": "https://www.newyorkfed.org/markets/reference-rates/sofr",
        "transformation": "None. Levels as published.",
        "decimals": 2,
        "kind": "daily",
    },
    {
        "id": "BAMLH0A0HYM2",
        "name": "High-yield bond spread (ICE BofA US High Yield OAS)",
        "why": "Public-market credit stress. The closest liquid comparison to direct lending.",
        "units": "Percentage points over Treasuries",
        "frequency": "Daily",
        "source": "ICE Data Indices, via FRED",
        "original_source_url": "https://fred.stlouisfed.org/series/BAMLH0A0HYM2",
        "transformation": "None. Option-adjusted spread, levels as published.",
        "decimals": 2,
        "kind": "daily",
    },
    {
        "id": "BAMLC0A4CBBB",
        "name": "BBB corporate bond spread (ICE BofA BBB US Corporate OAS)",
        "why": "Shows whether stress in high yield is spreading to the investment-grade boundary.",
        "units": "Percentage points over Treasuries",
        "frequency": "Daily",
        "source": "ICE Data Indices, via FRED",
        "original_source_url": "https://fred.stlouisfed.org/series/BAMLC0A4CBBB",
        "transformation": "None. Option-adjusted spread, levels as published.",
        "decimals": 2,
        "kind": "daily",
    },
    {
        "id": "DRTSCILM",
        "name": "Banks tightening C&I loan standards (large and mid-sized firms)",
        "why": "When banks tighten, borrowers turn to private lenders. Above zero means net tightening.",
        "units": "Net percent of banks tightening",
        "frequency": "Quarterly",
        "source": "Board of Governors of the Federal Reserve System (Senior Loan Officer Survey), via FRED",
        "original_source_url": "https://www.federalreserve.gov/data/sloos.htm",
        "transformation": "None. Net percentage as published.",
        "decimals": 1,
        "kind": "quarterly",
    },
    {
        "id": "DRBLACBS",
        "name": "Delinquency rate on business loans, all commercial banks",
        "why": "A hard-data read on how business loans are actually performing.",
        "units": "Percent of loans, seasonally adjusted",
        "frequency": "Quarterly",
        "source": "Board of Governors of the Federal Reserve System, via FRED",
        "original_source_url": "https://www.federalreserve.gov/releases/chargeoff/",
        "transformation": "None. Levels as published.",
        "decimals": 2,
        "kind": "quarterly",
    },
    {
        "id": "NFCI",
        "name": "Chicago Fed National Financial Conditions Index",
        "why": "Overall market health. Positive means tighter than average conditions; negative means looser.",
        "units": "Index, 0 = average conditions",
        "frequency": "Weekly",
        "source": "Federal Reserve Bank of Chicago, via FRED",
        "original_source_url": "https://www.chicagofed.org/research/data/nfci/current-data",
        "transformation": "None. Index as published.",
        "decimals": 2,
        "kind": "weekly",
    },
]

# Official, primary-source feeds only. Add more here (e.g. Treasury/FSOC) once you have confirmed the feed URL.
NEWS_FEEDS = [
    ("Federal Reserve", "https://www.federalreserve.gov/feeds/press_all.xml"),
    ("Federal Reserve (banking regulation)", "https://www.federalreserve.gov/feeds/press_bcreg.xml"),
    ("SEC", "https://www.sec.gov/news/pressreleases.rss"),
]
NEWS_PER_FEED = 8
NEWS_TOTAL = 20


def http_get(url, retries=3, timeout=30):
    last = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.read()
        except (urllib.error.URLError, TimeoutError) as exc:
            last = exc
            time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"GET failed for {url.split('?')[0]}: {last}")


def fred(endpoint, api_key, **params):
    params.update({"api_key": api_key, "file_type": "json"})
    url = f"{FRED_BASE}/{endpoint}?{urllib.parse.urlencode(params)}"
    return json.loads(http_get(url))


def fetch_series(cfg, api_key):
    meta = fred("series", api_key, series_id=cfg["id"])["seriess"][0]
    obs = fred(
        "series/observations", api_key, series_id=cfg["id"], observation_start=SAMPLE_START
    )["observations"]
    # FRED marks missing values with "."; drop them.
    points = [[o["date"], float(o["value"])] for o in obs if o["value"] not in (".", "")]
    if not points:
        raise RuntimeError(f"{cfg['id']}: no observations returned")
    out = {k: v for k, v in cfg.items()}
    out.update(
        {
            "fred_title": meta.get("title"),
            "fred_last_updated": meta.get("last_updated"),
            "latest_date": points[-1][0],
            "latest_value": points[-1][1],
            "first_date": points[0][0],
            "observations": points,
        }
    )
    return out


def fetch_news():
    items, errors = [], []
    for label, url in NEWS_FEEDS:
        try:
            root = ET.fromstring(http_get(url, retries=2))
            count = 0
            for item in root.iter("item"):
                title = (item.findtext("title") or "").strip()
                link = (item.findtext("link") or "").strip()
                pub = item.findtext("pubDate") or ""
                try:
                    when = email.utils.parsedate_to_datetime(pub).astimezone(dt.timezone.utc)
                    published = when.isoformat()
                except (TypeError, ValueError):
                    published = ""
                if title and link:
                    items.append({"source": label, "title": title, "link": link, "published": published})
                    count += 1
                if count >= NEWS_PER_FEED:
                    break
            print(f"news OK   {label}: {count} items")
        except Exception as exc:  # noqa: BLE001 - feeds are best-effort
            errors.append(f"{label}: {exc}")
            print(f"news FAIL {label}: {exc}")
    items.sort(key=lambda i: i["published"], reverse=True)
    return items[:NEWS_TOTAL], errors


def write_step_summary(rows, now_iso):
    path = os.environ.get("GITHUB_STEP_SUMMARY")
    if not path:
        return
    lines = [
        "## Refresh summary",
        f"Last successful refresh (UTC): `{now_iso}`",
        "",
        "| Series | Observations | Latest observation | Latest value |",
        "|---|---|---|---|",
    ]
    for s in rows:
        lines.append(f"| {s['id']} | {len(s['observations'])} | {s['latest_date']} | {s['latest_value']} |")
    with open(path, "a", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")


def main():
    api_key = os.environ.get("FRED_API_KEY", "").strip()
    if not api_key:
        sys.exit("FRED_API_KEY is not set. Add it as a repository secret (or export it locally).")

    results, failures = [], []
    for cfg in SERIES:
        try:
            s = fetch_series(cfg, api_key)
            results.append(s)
            print(f"FRED OK   {s['id']}: {len(s['observations'])} obs, latest {s['latest_date']} = {s['latest_value']}")
        except Exception as exc:  # noqa: BLE001
            failures.append(f"{cfg['id']}: {exc}")
            print(f"FRED FAIL {cfg['id']}: {exc}")

    if failures:
        sys.exit("Refresh failed; data.json left unchanged.\n" + "\n".join(failures))

    news, news_errors = fetch_news()
    now_iso = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat()
    payload = {
        "generated_at_utc": now_iso,
        "sample_start": SAMPLE_START,
        "series": results,
        "news": news,
        "news_errors": news_errors,
    }

    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    tmp = OUT_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, separators=(",", ":"))
    os.replace(tmp, OUT_PATH)  # atomic: a half-written file never replaces good data
    write_step_summary(results, now_iso)
    print(f"Wrote {OUT_PATH} at {now_iso}")


if __name__ == "__main__":
    main()
