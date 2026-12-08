# Step 4 handover to Step 5

- Join key: `applicant` (Step 2 IDs with the Step 3 merges, e.g. KIA -> HYUNDAI MOTOR). Never join on names.
- `step5_quadrant_input_PROD.csv`: every Step 3 firm with `future_score` (100 = average candidate, missing if fewer than
  5 newest families), `future_score_office_neutral` (sensitivity), `present_score` (Step 3, unchanged), `candidate`.
- `quadrant_positions_PROD.csv`: quadrant of every firm, split at the medians of the candidates with both scores.
- `quadrant_sensitivity_PROD.csv`: positions that change with the office-neutral score or with leave-one-firm-out medians.
- Client and client brands are shown for reference only, never as candidates.
- Use only an output directory whose `run_status.json` says `complete`; check the files against `step5_handover_manifest.json`.
