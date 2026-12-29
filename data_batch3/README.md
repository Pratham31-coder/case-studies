# Flurro case studies · Batch 3

This batch contains 67 B2B campaigns, 30 influencer and 37 PR. Each campaign has a unique ID and a source link. The same client can appear in more than one campaign.

- [all.jsonl](all.jsonl) contains one JSON object per line for graph ingestion.
- [index.csv](index.csv) contains the same records and fields for review.

## Working with the data

Use `id` as the campaign key. Keep `client`, `agency`, `channel`, `campaign` and `strategy` together. The source pages were retrieved with Scrapling. This batch publishes structured summaries and source links. Raw scraped pages are excluded.

Unlike earlier exports, this batch uses `campaign` and `source_title` for titles, `strategy` for campaign summaries and `reported_outcome` for results. Preserve `outcome_stage`, `measurement_basis` and `limitations` with each result.

All results are publisher-reported. Source checks confirm publication of the claims, not their independent accuracy. Core and supporting labels reflect the review, not independent verification. Some campaigns combined creators or PR with paid ads, events or other channels. Avoid assigning total program revenue to one tactic, treating pipeline as sales, or adding counts that may overlap. Some trade campaigns also reached consumers.
