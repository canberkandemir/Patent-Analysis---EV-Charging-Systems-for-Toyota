**Run basis:** live PROD. EPO PATSTAT Global, Autumn 2026; PROD publication anchor 2026-09-09.

### Main result
Ford leads the historical patent-position ranking; Toyota ranks 4 of 17 (81.43). The next higher-ranked firm is Hyundai Motor Group, 1.03 score points above Toyota. The cohort contains 17 scored firms out of 24 analytical entities; the RRF denominator parameter is c = 17.

| Rank | Firm | Present score | Families |
| --- | --- | --- | --- |
| 1 | Ford | 84.76 | 242 |
| 2 | Aulton | 82.82 | 25 |
| 3 | Hyundai Motor Group | 82.45 | 303 |
| 4 | Toyota | 81.43 | 230 |
| 5 | Huawei | 81.24 | 11 |

Toyota's best relative indicator rank is 3 (**globalization**); its lowest relative position is rank 7 (**influence and success**). The portfolio profile is:

| Indicator | Toyota value | Rank |
| --- | --- | --- |
| Volume | 1.30% | 4 |
| Influence | 1.234 | 7 |
| Success | 1.214 | 7 |
| Globalization | 2.790 | 3 |

### Robustness and specification changes
The two aggregation methods have Spearman rank correlation 0.877. Toyota ranks 4 with RRF and 6 with ratio to mean. State Grid's volume is 4.55 times the mean volume among scored firms, illustrating why rank fusion is appropriate for a shortlist. Ratios preserve magnitude and remain an alternative.

| Sensitivity scope | Minimum rank | Maximum rank | Specifications |
| --- | --- | --- | --- |
| changed cohort/specification | 1 | 6 | 35 |
| fixed primary | 1 | 6 | 26 |

The conditional family bootstrap has 300/300 valid draws for Toyota, mean rank 3.82, 95% percentile rank interval 2.00–6.00, observed rank range 1–8, and top-three frequency 35.0%. The interval is conditional on fixed eligibility, the selected identity policy and normalization reference; it is not the uncertainty of the entire method. A low-family portfolio can still have a volatile rank.

| Firm | Confirmed self / all pairs (lower bound) | Unresolved share | Main rank | Non-self upper-bound rank | Confirmed external lower-bound rank |
| --- | --- | --- | --- | --- | --- |
| Ford | 11.67% | 28.57% | 1 | 1 | 1 |
| Toyota | 21.16% | 22.93% | 4 | 4 | 5 |

Confirmed self-citations are a lower bound on same-firm citations; unresolved owners are neither assumed self nor external. The main Influence includes same-firm citations, excluding family self-loops only. The alternative bounds hold the original field/year normalization fixed. Toyota's rank with blocking patents as a fifth indicator is 5.

On the same 17 eligible firms, changing only Success moves Toyota from rank 1 with the raw grant share to rank 4 with the office-and-year adjusted ratio.

The following sequential comparison separates key specification choices. All rows apply the current client-brand exclusion; they are not exact reproductions of archived scores. Effects depend on the order of the changes.

| Sequential specification (all exclude client brands) | Eligible firms | Toyota rank |
| --- | --- | --- |
| Original shortlist; separate; 20 families; raw success | 11 | 2 |
| Merge Kia under Hyundai | 10 | 2 |
| Lower gate to 10 | 12 | 2 |
| Add five benchmark firms | 17 | 1 |
| Office-year-adjusted success (main) | 17 | 4 |

### Unscored entities
The missing scores below are kept as missing, not zero. Client brands are retained for context and not ranked as Toyota's competitors. Entrants without a mature comparable historical score have no comparable Magic Quadrant y-coordinate and are assessed separately in Step 4.

| Firm | Historical families | Reason |
| --- | --- | --- |
| Toyota Industries | 37 | client brand: not ranked as a competitor |
| China FAW | 6 | fewer than 10 families |
| Toyota Home | 4 | fewer than 10 families; client brand: not ranked as a competitor |
| CATL | 2 | fewer than 10 families |
| Toyota Research Institute | 1 | fewer than 10 families; client brand: not ranked as a competitor |
| FAW Toyota | 0 | fewer than 10 families; influence_coverage; success_coverage; globalization_coverage; missing indicator; client brand: not ranked as a competitor |
| Tianjin FAW Toyota | 0 | fewer than 10 families; influence_coverage; success_coverage; globalization_coverage; missing indicator; client brand: not ranked as a competitor |

### Mercedes-Benz
Mercedes-Benz has raw family success 2.23% and adjusted success 0.060 in the main window. The separate German legal-event audit covers 233 mature applications from the extraction window, with 1 grant flag Y and 666/666 events matched to an official definition. Early-publication and lapse records are consistent with a possible publication-and-lapse strategy, but do not establish intent or a refusal rate. Events can overlap on one application; no manual score correction is made.

This is a patent-position ranking, not a financial valuation, acquisition recommendation or enforceability assessment. Step 4 supplies the prospective score; Step 5 combines comparable present and future scores using the common analytical family mapping.
