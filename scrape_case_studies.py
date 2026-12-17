#!/usr/bin/env python3
"""
Case-study scraper: PR and influencer channels (Flurro marketing research).

Rules it follows (agreed with the team):
- Agency case-study pages only, from agencies that do only PR or only influencer.
- Max 8 case studies per agency, 50 per channel (100 total).
- Priority 1 agencies first; priority 2 rows are backups used only if a channel is short.
- Polite: obeys robots.txt, waits 2 s between requests, identifies itself honestly.
  No anti-bot / Cloudflare bypassing.

Fetching: Scrapling Fetcher (fast HTTP). If a page comes back nearly empty
(JavaScript site), it retries once with Scrapling DynamicFetcher (real browser).
If Scrapling is not installed it falls back to plain `requests`.

Usage
    python scrape_case_studies.py --dry-run           # list what it WOULD scrape, download nothing heavy
    python scrape_case_studies.py --per-channel 5     # quick test
    python scrape_case_studies.py                     # full run: 50 PR + 50 influencer
    python scrape_case_studies.py --no-browser        # never open a browser (HTTP only)

Output: data/<channel>/<file>.md + .json, data/index.csv, data/all.jsonl, data/failures.csv
"""
import argparse, csv, json, re, sys, time, hashlib
from collections import Counter
from datetime import date
from pathlib import Path
from urllib.parse import urljoin, urlparse, urldefrag
from urllib import robotparser

import requests
from bs4 import BeautifulSoup

try:
    import trafilatura
except ImportError:
    trafilatura = None

try:
    from scrapling.fetchers import Fetcher, DynamicFetcher
except ImportError:
    try:
        from scrapling.fetchers import Fetcher
        DynamicFetcher = None
    except ImportError:
        Fetcher = DynamicFetcher = None

HERE = Path(__file__).parent
OUT = HERE / "data"
UA = "Mozilla/5.0 (compatible; FlurroCaseStudyResearch/1.0; internal research)"
DELAY = 2.0
TIMEOUT = 30
MIN_TEXT = 400
MAX_PER_AGENCY = 8
MAX_LINKS_PER_HUB = 25

session = requests.Session()
session.headers.update({"User-Agent": UA, "Accept-Language": "en"})
_robots = {}
USE_BROWSER = True


# ---------------------------------------------------------------- fetching
def allowed(url):
    host = "{0.scheme}://{0.netloc}".format(urlparse(url))
    if host not in _robots:
        rp = robotparser.RobotFileParser()
        try:
            r = session.get(host + "/robots.txt", timeout=10)
            rp.parse(r.text.splitlines() if r.ok else [])
        except requests.RequestException:
            rp.parse([])
        _robots[host] = rp
    return _robots[host].can_fetch(UA, url)


def _html_of(page):
    """Get the HTML string out of a Scrapling response (works across versions)."""
    for attr in ("html_content", "body", "content"):
        v = getattr(page, attr, None)
        if v:
            return v.decode("utf-8", "replace") if isinstance(v, (bytes, bytearray)) else str(v)
    return ""


def _scrapling_get(url):
    try:
        page = Fetcher.get(url, timeout=TIMEOUT, headers={"User-Agent": UA}, follow_redirects=True)
    except TypeError:  # older Scrapling signature
        page = Fetcher().get(url, timeout=TIMEOUT)
    return getattr(page, "status", 200), _html_of(page)


def _scrapling_browser(url):
    kw = dict(headless=True, network_idle=True, timeout=TIMEOUT * 1000)
    try:
        page = DynamicFetcher.fetch(url, **kw)
    except TypeError:
        page = DynamicFetcher().fetch(url, **kw)
    return getattr(page, "status", 200), _html_of(page)


def _requests_get(url):
    r = session.get(url, timeout=TIMEOUT)
    if "html" not in r.headers.get("content-type", ""):
        return r.status_code, ""
    return r.status_code, r.text


def fetch(url, need_text=True):
    """Return (html, method, error)."""
    if not allowed(url):
        return None, "", "blocked by robots.txt"
    html, method, err = None, "", None
    try:
        if Fetcher:
            status, html = _scrapling_get(url); method = "scrapling-http"
        else:
            status, html = _requests_get(url); method = "requests"
        if status != 200:
            err = f"HTTP {status}"; html = None
    except Exception as e:  # network errors, timeouts
        err = str(e)[:150]; html = None
    time.sleep(DELAY)

    thin = html is None or (need_text and len(visible_text(html)) < MIN_TEXT)
    if thin and USE_BROWSER and DynamicFetcher and not (err or "").startswith("HTTP 404"):
        try:
            status, html2 = _scrapling_browser(url)
            if status == 200 and html2:
                html, method, err = html2, "scrapling-browser", None
        except Exception as e:
            err = err or ("browser: " + str(e)[:120])
        time.sleep(DELAY)
    if html is None and err is None:
        err = "empty page"
    return html, method, err


# ---------------------------------------------------------------- parsing
def visible_text(html):
    soup = BeautifulSoup(html, "html.parser")
    for t in soup(["script", "style", "noscript"]):
        t.decompose()
    return soup.get_text(" ", strip=True)


def find_case_links(hub_url, html, pattern):
    soup = BeautifulSoup(html, "html.parser")
    host = urlparse(hub_url).netloc.replace("www.", "")
    hub_clean = urldefrag(hub_url)[0].split("?")[0].rstrip("/")
    rx = re.compile(pattern, re.I)
    links = []
    for a in soup.find_all("a", href=True):
        url = urldefrag(urljoin(hub_url, a["href"]))[0].split("?")[0]
        p = urlparse(url)
        if p.scheme not in ("http", "https") or p.netloc.replace("www.", "") != host:
            continue
        if url.rstrip("/") == hub_clean or not rx.search(url):
            continue
        if re.search(r"/(page|category|tag|author|sector|service|services|type)/|/(case-studies|work|our-work|projects)/?$", url):
            continue
        if url not in links:
            links.append(url)
    return links[:MAX_LINKS_PER_HUB]


def extract(html, url):
    soup = BeautifulSoup(html, "html.parser")
    og = soup.find("meta", property="og:title")
    title = (og.get("content") if og else None) or (soup.title.string if soup.title else "") or url
    title = re.sub(r"\s+", " ", title).strip()
    text = trafilatura.extract(html, include_comments=False, include_tables=True, url=url) if trafilatura else None
    if not text:
        for t in soup(["script", "style", "nav", "header", "footer", "noscript", "form", "aside"]):
            t.decompose()
        main = soup.find("main") or soup.find("article") or soup.body or soup
        text = main.get_text("\n", strip=True)
    return title, re.sub(r"\n{3,}", "\n\n", text or "").strip()


METRIC = re.compile(r"(\d[\d,.]*\s?(%|x|X|k|K|M|B|million|billion)\b|\$\s?\d[\d,.]*|€\s?\d[\d,.]*|£\s?\d[\d,.]*|\d[\d,]*\+?\s+(pieces|placements|articles|mentions|leads|MQLs|SQLs|demos?|demo requests|sign-?ups|subscribers|trials|customers|users|downloads|installs|creators|influencers|views|impressions|backlinks))", re.I)
BUSINESS = re.compile(r"\b(leads?|MQLs?|SQLs?|demos?|demo requests?|sign-?ups?|signups|subscribers?|trials?|customers?|revenue|pipeline|ARR|MRR|sales|ROAS|ROI|CPA|CPL|cost per (lead|acquisition|install|sign-?up)|installs?|downloads?|bookings?|registrations?|purchases?)\b", re.I)
B2B_WORDS = re.compile(r"\b(B2B|SaaS|software|enterprise|fintech|martech|cybersecurity|API|developers?|IT|CIOs?|CMOs?|decision[- ]makers)\b")
YEAR = re.compile(r"\b(20(1[5-9]|2[0-6]))\b")


def key_results(text, limit=12):
    out = []
    for line in re.split(r"(?<=[.!?])\s+|\n", text):
        line = line.strip()
        if 15 < len(line) < 300 and METRIC.search(line) and line not in out:
            out.append(line)
        if len(out) >= limit:
            break
    return out


def proof_tag(results):
    """business result = numbers about leads/sign-ups/revenue; reach only = views/coverage."""
    if not results:
        return "no numbers"
    return "business result" if any(BUSINESS.search(r) for r in results) else "reach only"


def slug(s, n=60):
    s2 = re.sub(r"[^a-zA-Z0-9]+", "-", s).strip("-").lower()
    return s2[:n] or hashlib.md5(s.encode()).hexdigest()[:8]


INDEX_FIELDS = ["id", "channel", "source_type", "agency", "client", "title", "source_url", "b2b", "proof", "headline_claim",
                "latest_year_seen", "headline_result", "fetched_with", "words", "file"]


def save(case, channel_dir):
    name = f"{slug(case['agency'], 25)}__{slug(case['client'] or case['title'])}"
    (channel_dir / f"{name}.json").write_text(json.dumps(case, ensure_ascii=False, indent=2), encoding="utf-8")
    front = "\n".join(f"{k}: {json.dumps(case[k], ensure_ascii=False)}" for k in
                      ["id", "channel", "agency", "client", "title", "source_url", "scraped_on",
                       "source_type", "b2b", "proof", "headline_claim", "latest_year_seen", "numbers_are"])
    results = "\n".join(f"- {r}" for r in case["key_results"]) or "- (none detected)"
    (channel_dir / f"{name}.md").write_text(
        f"---\n{front}\n---\n\n# {case['title']}\n\nSource: {case['source_url']}\n\n"
        f"## Key results (auto-detected, agency-reported)\n{results}\n\n## Page text\n{case['text']}\n",
        encoding="utf-8")
    return name


# ---------------------------------------------------------------- main
def main():
    global USE_BROWSER
    ap = argparse.ArgumentParser()
    ap.add_argument("--per-channel", type=int, default=50)
    ap.add_argument("--channel", choices=["pr", "influencer"], help="only this channel")
    ap.add_argument("--dry-run", action="store_true", help="list the URLs it would scrape, save nothing")
    ap.add_argument("--no-browser", action="store_true", help="never use DynamicFetcher")
    ap.add_argument("--seeds", default="seed_urls.csv", help="URL list (batch 2: seed_urls_batch2.csv)")
    ap.add_argument("--sources", default="sources.csv", help="listing pages to search; 'none' to skip")
    ap.add_argument("--out", default="data", help="output folder (batch 2: data_batch2)")
    args = ap.parse_args()
    USE_BROWSER = not args.no_browser
    global OUT
    OUT = HERE / args.out

    print("Fetcher:", "Scrapling" if Fetcher else "requests (Scrapling not installed)",
          "| browser fallback:", "on" if (DynamicFetcher and USE_BROWSER) else "off")

    seeds = list(csv.DictReader(open(HERE / args.seeds, newline="", encoding="utf-8")))
    hubs = [] if args.sources.lower() == "none" else list(csv.DictReader(open(HERE / args.sources, newline="", encoding="utf-8")))
    channels = [args.channel] if args.channel else ["pr", "influencer"]

    counts, per_agency, seen = Counter(), Counter(), set()
    rows, failures, plan = [], [], []
    if not args.dry_run:
        OUT.mkdir(exist_ok=True)

    def take(url, channel, agency, client="", b2b="?", source_type="agency", headline_claim=""):
        key = url.rstrip("/").lower()
        if key in seen or counts[channel] >= args.per_channel or per_agency[agency] >= MAX_PER_AGENCY:
            return
        seen.add(key)
        if args.dry_run:
            counts[channel] += 1; per_agency[agency] += 1
            plan.append((channel, agency, client, url))
            print(f"  · {channel:10} {agency:20} {url}")
            return
        html, method, err = fetch(url)
        if err:
            failures.append({"url": url, "channel": channel, "agency": agency, "error": err})
            print(f"  ✗ {agency}: {url}  ({err})"); return
        title, text = extract(html, url)
        if len(text) < MIN_TEXT:
            failures.append({"url": url, "channel": channel, "agency": agency, "error": "too little text"})
            print(f"  ✗ {agency}: {url}  (too little text)"); return
        counts[channel] += 1; per_agency[agency] += 1
        results = key_results(text)
        years = [int(y[0]) for y in YEAR.findall(text)]
        if b2b == "?":
            b2b = "likely" if B2B_WORDS.search(text) else "check"
        case = {
            "id": f"{channel}-{counts[channel]:03d}", "channel": channel, "agency": agency,
            "client": client, "title": title, "source_url": url, "scraped_on": date.today().isoformat(),
            "b2b": b2b, "proof": proof_tag(results), "latest_year_seen": max(years) if years else "",
            "source_type": source_type, "headline_claim": headline_claim,
            "numbers_are": ("first-hand company/founder account (self-reported)" if source_type == "founder"
                            else "agency-reported (not independently verified)"),
            "key_results": results, "fetched_with": method, "words": len(text.split()), "text": text,
        }
        d = OUT / channel; d.mkdir(exist_ok=True)
        name = save(case, d)
        rows.append({k: case.get(k, "") for k in INDEX_FIELDS} |
                    {"headline_result": results[0] if results else "", "file": f"{channel}/{name}.md"})
        print(f"  ✓ [{case['id']}] {agency}: {title[:60]}  ({case['proof']})")

    for prio in ("1", "2"):
        label = "main agencies" if prio == "1" else "backups (only if a channel is short)"
        for ch in channels:
            if counts[ch] >= args.per_channel:
                continue
            print(f"\n== {ch.upper()} · {label} · known pages")
            for r in seeds:
                if r["channel"] == ch and r["priority"] == prio:
                    take(r["url"], ch, r["agency"], r["client"], r["b2b"],
                         r.get("source_type") or "agency", r.get("headline_claim") or "")
            print(f"== {ch.upper()} · {label} · agency listing pages")
            for r in hubs:
                if r["channel"] != ch or r["priority"] != prio or counts[ch] >= args.per_channel:
                    continue
                if per_agency[r["agency"]] >= MAX_PER_AGENCY:
                    continue
                print(f"- {r['agency']}: {r['hub_url']}")
                html, _, err = fetch(r["hub_url"], need_text=False)
                if err:
                    failures.append({"url": r["hub_url"], "channel": ch, "agency": r["agency"], "error": "listing page: " + err})
                    print(f"  ✗ listing page ({err})"); continue
                for link in find_case_links(r["hub_url"], html, r["link_pattern"]):
                    take(link, ch, r["agency"])

    if not args.dry_run:
        with open(OUT / "index.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=INDEX_FIELDS); w.writeheader(); w.writerows(rows)
        with open(OUT / "all.jsonl", "w", encoding="utf-8") as f:
            for p in sorted(OUT.glob("*/*.json")):
                f.write(json.dumps(json.loads(p.read_text(encoding="utf-8")), ensure_ascii=False) + "\n")
        with open(OUT / "failures.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=["url", "channel", "agency", "error"]); w.writeheader(); w.writerows(failures)

    print("\n================ SUMMARY ================")
    for ch in channels:
        mine = [r for r in rows if r["channel"] == ch]
        b2b = sum(1 for r in mine if r["b2b"] in ("yes", "likely"))
        biz = sum(1 for r in mine if r["proof"] == "business result")
        line = f"{ch:10} {counts[ch]:3}/{args.per_channel}"
        if not args.dry_run and mine:
            line += f" | B2B {b2b} ({100*b2b//len(mine)}%) | business-result proof {biz}"
        print(line)
        if counts[ch] < args.per_channel:
            print(f"  -> {args.per_channel - counts[ch]} short: add rows to seed_urls.csv and re-run.")
    print("Per agency:", dict(per_agency))
    if failures:
        print(f"Failed: {len(failures)} (see data/failures.csv)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
