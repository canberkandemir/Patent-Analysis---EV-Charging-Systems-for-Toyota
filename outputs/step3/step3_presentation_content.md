# Step 3 — Presentation content

**Run basis:** live PROD. EPO PATSTAT Global, Autumn 2026; PROD publication anchor 2026-09-09.

## Slide 1 — Present score: method and portfolio scope
- 2010–2018 priority cohorts, 17,754 sector families; five-year citation windows; 10-family and 80% coverage gates.
- Volume, normalized Influence, office-year-adjusted Success and Globalization; 25% each, scaled RRF (c = 17).
- Equal weights suit the heterogeneous EV charging sector; RRF limits dominance by skewed volume. Alternative weight/method rankings are tested.
- Hyundai Motor Group consolidates Kia's overlapping families under the existing Hyundai id. Volkswagen remains separate; Toyota client brands are not ranked as rivals.

## Slide 2 — Current ranking
**Headline: Ford leads the historical patent-position ranking; Toyota ranks 4 of 17 (81.43).**

| Rank | Firm | Present score | Families |
| --- | --- | --- | --- |
| 1 | Ford | 84.76 | 242 |
| 2 | Aulton | 82.82 | 25 |
| 3 | Hyundai Motor Group | 82.45 | 303 |
| 4 | Toyota | 81.43 | 230 |
| 5 | Huawei | 81.24 | 11 |

**Figure:** `present_score_PROD.png`. Toyota dark blue, other firms grey. The next higher-ranked firm is Hyundai Motor Group, 1.03 score points above Toyota.

On the same 17 eligible firms, changing only Success moves Toyota from rank 1 with the raw grant share to rank 4 with the office-and-year adjusted ratio.

## Slide 3 — Robustness and limitations
- RRF vs ratio-to-mean Spearman 0.877; Toyota mean-method rank 6.
- The conditional family bootstrap has 300/300 valid draws for Toyota, mean rank 3.82, 95% percentile rank interval 2.00–6.00, observed rank range 1–8, and top-three frequency 35.0%.
- The confirmed self-citation and external-only bounds, alternative weights and office-adjusted grants are reported in the appendix. Small portfolios have more sampling uncertainty.
- 7 entities retain missing Present Scores; five are client brands. Their unobserved historical scores remain missing.

**Figure:** `bootstrap_rank_intervals_PROD.png`.

### Appendix figures
`indicator_rank_heatmap_PROD.png`, `rank_sensitivity_PROD.png`, `window_audit_PROD.png`, `success_rank_comparison_PROD.png`.

**Footer:** EPO PATSTAT Global, Autumn 2026.

The Magic Quadrant joins on the supplied canonical analytical ids and deduplicated family links. The score measures relative historical patent position, not monetary value.
