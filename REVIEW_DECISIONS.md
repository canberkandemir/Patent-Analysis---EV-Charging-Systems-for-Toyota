# Step 3 · Peer-review closure record

Basis: the executed `step3_final_round2 (1).ipynb` and its recorded live `step3_round2_run.zip`, plus the subsequent teammate review. The previous working code is retained where the review requests only textual, path or dead-code changes.

| Review item | Implementation |
|---|---|
| Complete source delivery | The notebook, `src/present_score.py`, `src/reporting.py`, `tests/`, independent validator, reference scores and README ship together. |
| Edition label | All chart footers use `Source: EPO PATSTAT Global, Autumn 2026`. The live anchor must still equal `2026-09-09`; the appendix explains the distinction between an observed snapshot date and an authoritative edition identifier. |
| Old output files | A clean archive contains only current source and validation files. The new live output directory regenerates reports and handover from one ranking. Older packages are provenance and remain outside the current deliverable. |
| Literature | The appendix associates each indicator with the Kickoff bibliography (p. 26). Squicciarini et al. (2013) motivate multidimensional indicators; the equal weights remain an explicit project design choice, guided by OECD/JRC (2008). |
| Toyota ranking story | The paired comparison isolates Success on the same 17 companies: raw-grant rank 1, adjusted rank 4. The generated narrative and slide derive the ranks from the current CSV. |
| Text and legal events | Descriptive Influence and self-citation text; Mercedes legal-event counts stated from the prior live run and recalculated in the next run. No claim that lapse records prove intent. Missing scores remain missing. |
| Paths | Relative paths match Step 2. The exact decompressed sector hash and mandatory upstream hashes are still checked. |
| Dead code | Unused TLS206 import, old path discovery, citation origin and citing-office query fields, unused EP grant columns and redundant factorial variables removed. The blocking-patent calculation still uses unique cited/citing family pairs and X/I categories. The sensitivity chart's comment reflects 25 alternatives in the previous run. |
| Coverage and firm selection | The 80% gate protects against incomplete indicator coverage; no >=10-family entity was additionally excluded by this gate in the preceding live run. NIO (114), LSIS (148) and Panasonic (113) are outside the purposive fixed shortlist-plus-five benchmark scope, not below the minimum count. The ranking is not exhaustive. |
| Supporting input mismatch | The recorded live `name_methods_PROD.csv` differed from the original supporting hash. The required inputs all matched. The expected hash is retained and any actual mismatch reported, without failing on unused supporting files. |

## Preserved methodological decisions

- One primary specification: historical priority window 2010–2018, five-year citation windows, minimum ten families, 80% coverage, four equal-weight indicators, scaled RRF, office-and-filing-year-adjusted Success.
- Kia is mapped into `HYUNDAI MOTOR` (303 historical and 700 all-year unique families). Volkswagen remains separate from Audi and Porsche. Five Toyota client brands remain unscored; Toyota Motor remains the client benchmark.
- Blocking patents remain a sensitivity specification; no EP-only variant is added because it would change the existing suite of results. Unused EP-only family columns are removed.
- Bootstrap sample ordering, seed, draws, scoring module and all other calculations are preserved.

## Validation and release condition

The local replay of recorded live Round 2 inputs passed 69/69 checks and the test suite passed 12/12. All 24 eligibility rows, 17 primary scores/ranks, scenario outputs, self-citation sensitivity, 300 bootstrap replicates, and Step 5 score rows matched the recorded run. All eleven chart footers and dimensions were checked. The updated `src/present_score.py` is byte-identical to the previous source; only the test's notebook-path selection changes to target this copy. The independent validator is updated to accommodate the metadata cleanup and adds regression and report checks. The reporting module generates the revised text and references. No new live SQL was executed locally. The notebook's final cell requires score equality before it marks a fresh TIP run complete. The team's new live execution and replacement of old files in their local review/repository folder remain necessary before the final push.
