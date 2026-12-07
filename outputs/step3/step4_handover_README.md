# Step 3 handover to steps 4 and 5

- Join key: `applicant`, the step 2 applicant id. Never join on names or labels.
- Step 2 family mapping: apply `merged_applicants` of `methodology_PROD.json` (KIA to HYUNDAI MOTOR: 189 of Kia's 190 families of 2010-2018 are co-filed) and drop duplicate (unit_id, applicant) pairs. `step4_analysis_applicant_families_PROD.csv` holds the result for the firms of the registry.
- `step4_company_registry_PROD.csv` and `step5_present_score_PROD.csv`: every firm, scored or not. A missing present score stays missing; `eligibility_reason` says why. `label` and `color` give each firm the standard display name and bar/marker colour (Toyota dark blue, other firms grey). `series_color` is the distinct multi-series line colour. Client brands are not ranked or acquisition candidates.
- `step4_family_metadata_PROD.csv`: all 59,336 families. `first_publn_year_raw` is not capped at 2025, so a recent cohort can include 2026; `recent_cohort` flags a first publication in 2024-2025; `recent_cpc_cohort` flags CPC extraction through 2026 (partial year).
- A backtest at an earlier date needs its own queries of CPC codes and backward citations at that date.
- Use only a completed output directory whose `run_status.json` says `complete`. Do not mix archived scores with this score. Do not commit raw patent extracts or caches.
