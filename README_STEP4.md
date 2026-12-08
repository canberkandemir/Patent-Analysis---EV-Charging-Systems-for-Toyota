# Step 4 · Future Value Score (EV charging · client Toyota · Team 35)

Step 4 scores where each firm is **heading**, from its newest patent families, using only what is public on the day
each family is **first published** (day 0). It produces the horizontal axis of the Magic Quadrant (Future Score);
the vertical axis is the Step 3 Present Score.

## Files

| Path | Content |
|---|---|
| `step4.ipynb` | the analysis: PATSTAT queries (cached), ingredients, models, backtest, Future Score, quadrant, handover |
| `src/feature_extraction.py` | day-0 filter, literature and CPC ingredients, prior-year percentiles, day-0 text, embeddings, text novelty |
| `src/future_score.py` | target, models, configuration choice, bootstrap, firm aggregation, Future Score, quadrant and its sensitivity |
| `src/backtesting.py` | frozen-time backtest (configuration chosen at each T on data known at T), nested aggregation check |
| `tests/test_future_score.py` | unit tests on synthetic data: temporal leakage, labels, scores, quadrant |
| `validation/verify_step4.py` | independent check of the exported files; writes `outputs/step4/independent_validation.txt` |

## Inputs (verified by SHA-256 at the start of the notebook)

- Step 0: `excels/EV_CS_Final_Patents_toyota_v3_PROD_1990_2025.csv.gz` (59,336 families), checked against the hash
  recorded by Step 3 (`outputs/step3/methodology_PROD.json`, `input_manifest`).
- Step 2: `outputs/step2/applicant_families_PROD.csv`, checked against the same manifest.
- Step 3: `outputs/step3/` with `run_status.json` = `complete`; the handover files are checked against
  `outputs/step3/handover_manifest.json` (firm registry, family links with the Kia → Hyundai merge, Present Score).
- PATSTAT PROD on the EPO Technology Intelligence Platform (publication anchor 2026-09-09).

## How to run (TIP)

1. Put `step4.ipynb`, `src/`, `tests/`, `validation/` and this README in the project folder (the folder that contains
   `excels/` and `outputs/`). Step 3 also keeps its modules in `src/`: the Step 4 modules sit next to them.
2. Optional: `python -m pytest tests/test_future_score.py -q` (no PATSTAT needed).
3. Open `step4.ipynb` and **Run All**. The first run queries PATSTAT and computes the text embeddings
   (model `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`, pinned revision `e8f8c211…`); both are cached
   in `step4_run/`, a working folder that is never committed.
4. The last cell runs `validation/verify_step4.py`; the run is valid only if it reports no FAIL and
   `outputs/step4/run_status.json` says `complete`.

## Outputs (`outputs/step4/`)

- Patent level: `patent_level_*`, `beyond_literature_*`, `text_*`, `language_bias_check`, `literature_definition_sensitivity`.
- Firm level: `backtest_*` (including `backtest_configuration_choices` and `backtest_nested`), `step4_future_score`.
- Quadrant: `magic_quadrant` (figure), `quadrant_positions`, `quadrant_sensitivity`.
- Handover to Step 5: `step5_quadrant_input`, `step5_handover_README.md`, `step5_handover_manifest.json` (SHA-256).
- Run records: `methodology_PROD.json`, `run_status.json`, `tip_requirements_snapshot.txt` (package versions),
  `independent_validation.txt`.

## Method in brief

- Unit: DOCDB family. Day 0: the family's first publication. Codes, people, family size, citations and text are read
  only from the applications already **published** on day 0.
- Target: highly cited = more distinct citing families in publication years 0–3 after day 0 than the 80th percentile
  of the cohort (priority year × first filing office).
- Models: literature set of Tutorial 5 (Han et al., 2022 approach) vs our configuration chosen on validation years
  (fit 2010–2015, validate 2016–2017), tested on priority 2018–2021 with a paired bootstrap.
- Firm score: mean of the family scores of the newest families (published 2024–2025, priority ≥ 2022);
  Future Score = 100 × firm value ÷ mean of the candidate firms. Chosen by a frozen-time backtest (T = 2016–2019).
- Seed 35 everywhere. Scores are uncalibrated probabilities: they rank, they are not chances.

## Limitations

Citations are a proxy of impact; CPC codes are today's classification and firm ownership is today's (no history in
PATSTAT); about 2% of the Step 0 families are likely off-topic; the test years were seen during development
(no untouched labelled years remain), so the backtest and its nested check are the additional evidence.
