# Flurro case studies: PR and influencer (100 pages)

Agency case studies for the PR and influencer channels, scraped for the team's knowledge graph.
This repo only **collects** the case studies. It does not build the graph.

## What is in here

| File | What it is |
|---|---|
| `AGENCIES.md` | Which agencies were chosen and why (the rules we followed) |
| `seed_urls.csv` | All 100 case-study pages, checked by hand (priority 2 rows are backups) |
| `sources.csv` | Backup listing pages, used only if some pages fail |
| `scrape_case_studies.py` | The scraper (Scrapling) |
| `data/index.csv` | One row per case study: agency, client, B2B, proof type, year, headline number |
| `data/all.jsonl` | Every case study, one JSON per line. **Use this as input for the knowledge graph** |
| `data/pr/*.md`, `data/influencer/*.md` | One readable file per case study |
| `data/failures.csv` | Pages that could not be fetched |

Fields in each case study: `id, channel, agency, client, title, source_url, scraped_on, b2b,
proof (business result / reach only / no numbers), latest_year_seen, key_results, text`.
All numbers are **agency-reported**, not independently verified.

## Step-by-step (run on your laptop)

**1. Check Python (needs 3.10 or newer)**
```bash
python3 --version
```

**2. Unzip the folder and open a terminal inside it**
```bash
cd ~/Documents/flurro-case-studies
```

**3. Create a virtual environment and install**
```bash
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
scrapling install                  # downloads the browser used for JavaScript pages (one time)
```
If `scrapling install` fails, skip it and add `--no-browser` to the commands below.

**4. Dry run: see what it will scrape (nothing is saved)**
```bash
python scrape_case_studies.py --dry-run
```

**5. Small test: 3 per channel**
```bash
python scrape_case_studies.py --per-channel 3
```
Open `data/index.csv` and one `.md` file to check they look right. Then delete the test output:
```bash
rm -rf data
```

**6. Full run: 50 PR + 50 influencer** (about 15–25 minutes; it waits 2 s between pages on purpose)
```bash
python scrape_case_studies.py
```

**7. Review (5–10 minutes)**
Open `data/index.csv` and check each row:
- Is it a real case study (not a service or blog page)? If not, delete its row and its `.md`/`.json`.
- `b2b` column: aim for 70%+ yes or likely in each channel.
- `latest_year_seen`: prefer 2022 or later.
If a channel ends up short, add more pages to `seed_urls.csv` and run step 6 again.

**8. Push to GitHub (keep the repo PRIVATE: the page text belongs to the agencies)**
Create an empty **private** repo on github.com called `flurro-case-studies`, then:
```bash
printf ".venv/\n__pycache__/\n" > .gitignore
git init
git add .
git commit -m "Add 100 agency case studies (50 PR, 50 influencer)"
git branch -M main
git remote add origin https://github.com/<your-username>/flurro-case-studies.git
git push -u origin main
```
On GitHub: **Settings → Collaborators → Add people** and add your colleague. Then post the link in the group.

## Doing it with Claude Code instead

Open a terminal in this folder, run `claude`, and paste:

> Set up a Python virtual environment here, install requirements.txt, run `scrapling install`,
> then run `python scrape_case_studies.py --per-channel 3` as a test and show me data/index.csv.
> If it looks fine, delete data/ and run the full scrape. Then show me the summary,
> list rows in data/index.csv that don't look like real case studies, and wait for my OK
> before deleting anything or pushing to GitHub.

## Scraping rules this tool follows
- Obeys each site's robots.txt and waits 2 s between requests.
- Identifies itself honestly (`FlurroCaseStudyResearch/1.0`). No anti-bot or Cloudflare bypassing.
- Max 8 case studies per agency, 50 per channel.
