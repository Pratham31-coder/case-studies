# Batch 2: 100 high-quality case studies (68 PR + 32 influencer)

## Rules (Prakash sir's guidelines + a stricter quality bar)
1. **Only two kinds of source** (column `source_type`):
   - `agency`: a case study published by a **PR-only or influencer-only agency** (on its own site, or on the
     Vendry / casestudies.com directories, which host agency-submitted case studies). Same as sir's original rule.
   - `founder`: a **first-hand write-up by the company or founder who ran the campaign**. Sir asked for real
     founder experiences instead of trusting vendor claims.
   - Excluded: integrated or general marketing agencies, software vendors' own case studies, second-hand
     articles, and LinkedIn or Reddit posts (their terms don't allow scraping).
2. **Business numbers only.** Every case reports leads, MQLs, demo requests, sign-ups, customers, deals,
   pipeline, revenue, sales, ROAS, ROI or cost per acquisition. Coverage, views, impressions or
   "media value" alone do not qualify. Clients must be named.
3. **Failures are included on purpose.** Some founder write-ups show money spent with poor results
   (Convex: about $100K on sponsorships with poor return; a side project: $800 and 0 paying customers).
   Sir wants proof of what works *and* what doesn't.
4. No repeats from batch 1; max 8 cases per agency.
5. All numbers are self-reported (agency or company) and tagged, not verified.

## PR: 68 cases (54 B2B)
- **64 agency cases** from PR agencies. Examples:
  - SonicWall / Alloy: 1,381 MQLs in 24 hours.
  - OfficeSpace / Chirp: 181 leads, 165 demos, $140K ARR.
  - Solutionary / 10Fold: 1,000+ sales leads.
  - Siemens / A D Communications: 113 leads at £385 per lead.
  - PlayerLync / Volume PR: $1M in sales.
- **4 founder cases** about getting press:
  - VentureApp: 1,300 sign-ups in 2 days.
  - Productboard: TechCrunch Disrupt.
  - A travel app: about 2,000 users from Buzzfeed.
  - Foraged: one TechCrunch article led to a $2.7M seed round.

## Influencer: 32 cases (8 B2B)
- **16 agency cases** from 8 influencer-only agencies:
  - Ubiquitous
  - House of Marketers
  - Territory Influence
  - Hello There
  - Noise Media
  - Postgame
  - Marketing Girlies (Gamma's UGC agency)
- **16 founder cases**, including:
  - Gamma: creators drove 1 in 3 sign-ups.
  - Ahrefs: over $1M spent on creator sponsorships.
  - A B2B SaaS founder: $47K on influencers brought 23 customers.
  - Convex: about $100K on sponsorships, poor return.
  - MonAi: a creator partnership took it from $300 to $12K MRR.
  - Newsletter sponsorships: $52 per user, and $0.35 per click with 16 sales.

## Why PR has more than influencer (a finding for sir)
We scanned about 480 influencer cases on Vendry plus agency sites. Influencer-only agencies almost never publish
business numbers; most report views, CPM and engagement. Cases with sales or sign-ups are mostly
B2C. B2B proof comes almost only from founders who tracked it themselves. This supports sir's point:
influencer results are rarely tracked to revenue, so **we must track it ourselves** (unique links, promo
codes, "how did you hear about us").

## Flags to check after scraping
- Nanit "conversions +290%": check what counts as a conversion.
- Gabriel Marketing Group is one page with 15 short cases (only 3 have business numbers).
- Indie Hackers, Medium and DEV pages: if robots.txt blocks them, they will show in failures.csv.

## Run it
```
python scrape_case_studies.py --seeds seed_urls_batch2.csv --sources none --out data_batch2 --per-channel 70
```
The summary will say "pr 68/70" and "influencer 32/70", so both show as short. That's expected; the batch total is 100.
