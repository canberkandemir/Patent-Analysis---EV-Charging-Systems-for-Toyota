# Step 3 — Technical appendix

**Run basis:** live PROD. EPO PATSTAT Global, Autumn 2026; PROD publication anchor 2026-09-09.

## A. Data and observation window
Step 0 supplies 59,336 DOCDB families. The historical priority window is 2010–2018, with 17,754 sector families, of which 17,712 (99.76%) have complete five-year forward-citation windows. The last publication date (2026-09-09) dates the shared snapshot used for the Autumn 2026 display label, consistent with Step 2; it is not an authoritative edition identifier by itself. Supporting input differences: name_methods_PROD.csv (different). These files are not scoring inputs. The cutoff is 2025; mature national/regional applications have at least 5 filing years of elapsed time. The minimum annual five-year coverage within the historical window is 99.48%; the following priority year has 78.30% coverage. The extraction window also supports alternative historical windows. Queries use the same invention-patent, family and artificial-record filters as Step 2. Source snapshot checks cover the Step 0 SHA-256 and all required Step 2 exports; supporting exports are audited separately. No missing window is set to zero.

## B. Firm identities and gate
The Step 2 shortlist plus Honda, BYD, ABB, Siemens and Bosch is the candidate universe. Kia is mapped to the existing Step 2 id `HYUNDAI MOTOR`, displayed as Hyundai Motor Group. The 302 and 190 portfolios overlap on 189 historical families and have a union of 303; the all-year union is 700. This is a targeted analytical deduplication, not an inference of full ultimate ownership. The Step 2 ids and other ownership boundaries stay intact. Volkswagen AG remains separate from Audi and Porsche, which are outside the shortlist. Five Step 2 client brands remain in the registry, unscored and outside the acquisition candidate set. Toyota Motor is the client benchmark. NIO (114), LSIS (148) and Panasonic (113) have substantial historical portfolios but fall outside the fixed shortlist-plus-five benchmark design; they are not excluded by the volume gate. The ranking is not exhaustive.

| Case | Sum of individual portfolios | Union | Co-filed families | Decision |
| --- | --- | --- | --- | --- |
| Volkswagen/Audi/Porsche | 365 | 357 | 8 | retain Step 2 identities; no group merge |
| Toyota Motor / Toyota Industries | 267 | 264 | 3 | retain Step 2 identities; no group merge |

The gate is at least 10 historical families (Tutorial 4's scaled example) and 80% family coverage for Influence, Success and Globalization; missing indicators and client brands are excluded. 17/24 are scored. The coverage gate excludes 0 entities with at least 10 historical families in this run. A five-family threshold is diagnostic only; bootstrap results quantify small-portfolio sampling sensitivity.

## C. Four indicators
| Dimension | Definition | Literature (Kickoff p. 26) |
| --- | --- | --- |
| Volume | Distinct firm-owned families / all sector families in 2010–2018; full counting between independent firms. | Ernst (1998) |
| Influence | Five-year family-to-family forward citations (year lag 0–5, citing family counted once, family self-loops removed), divided by mean for the same selected CPC subclass and priority year. Fallback to year-only for missing CPC or cohorts below 10 observed families. | Hall, Jaffe & Trajtenberg (2001, 2005) |
| Success | Mean over firm families of observed/expected grants of mature national/regional applications, comparing each application with the sector office × filing-year grant rate; office mean fallback below 20 applications. Zero expected grants are undefined. WO, kind T and late applications are excluded. Raw family grant share and application-weighted share are alternatives. | Guellec & van Pottelsberghe (2000) |
| Globalization | Mean distinct national/regional filing offices per family; exclude WO and kind T, EP counts as one office. Quadrilateral share (CN/EP/JP/US) is a refinement. | Harhoff, Scherer & Vopel (2003) |

Five-year normalization in the scoring window: 13,095 CPC-year, 4,617 year-only fallback, 42 incomplete. Forward citations measure a bibliographic influence proxy, not direct proof of knowledge transfer. Grant flags describe observed status, not completed decisions or refusals. Filing offices indicate protection strategy, not current enforceability.

On the same 17 eligible firms, changing only Success moves Toyota from rank 1 with the raw grant share to rank 4 with the office-and-year adjusted ratio.

### German legal-event evidence
Mercedes-Benz has raw family success 2.23% and adjusted success 0.060 in the main window. The separate German legal-event audit covers 233 mature applications from the extraction window, with 1 grant flag Y and 666/666 events matched to an official definition. Early-publication and lapse records are consistent with a possible publication-and-lapse strategy, but do not establish intent or a refusal rate. Events can overlap on one application; no manual score correction is made.

| DE event code | Official description returned by TLS803 | Distinct applications |
| --- | --- | --- |
| R230 | REQUEST FOR EARLY PUBLICATION | 199 |
| R012 | REQUEST FOR EXAMINATION VALIDLY FILED | 18 |
| R119 | APPLICATION DEEMED WITHDRAWN, OR IP RIGHT LAPSED, DUE TO NON-PAYMENT OF RENEWAL FEE | 200 |
| R002 | REFUSAL DECISION IN EXAMINATION/REGISTRATION PROCEEDINGS | 2 |

## D. Weighting and aggregation
EV charging spans vehicle makers, charging equipment, power electronics, grid infrastructure and software/interoperability. Scale matters for complex systems and standards; normalized citation influence measures technological contribution; success controls for office mix; globalization captures the importance of multi-market protection. No defensible single sector weight dominates these dimensions, so equal weights are the transparent baseline. Squicciarini, Dernis & Criscuolo (2013) motivate the multidimensional use of patent-quality indicators; equal weighting itself is our explicit design choice, guided by OECD/JRC (2008), not a weighting rule claimed to come from that paper. Sector-motivated alternatives test scale/standards, impact and international protection (Tutorial 4 §8.4; OECD/JRC 2008). We do not select weights to improve Toyota's rank.

| Weight scenario | Volume | Influence | Success | Globalization | Toyota rank (RRF) |
| --- | --- | --- | --- | --- | --- |
| equal | 25% | 25% | 25% | 25% | 4 |
| scale standards | 35% | 25% | 15% | 25% | 3 |
| technology impact | 15% | 45% | 20% | 20% | 5 |
| global protection | 15% | 25% | 25% | 35% | 4 |

The selected scaled RRF score is `100 * sum_k w_k * (c+1)/(c+r_fk)`, with c = 17, higher indicators ranked first and shared best ranks for ties. RRF limits dominance by a skewed volume indicator (State Grid is 4.55 times the mean scored firm's volume). Ratio-to-mean weighted aggregation retains magnitude information and is a sensitivity specification, not a second official ranking. Spearman = 0.877. Scores are relative to the eligible cohort and cannot be compared directly across changing cohorts.

## E. Current results
| Rank | Firm | Families | Volume | Influence | Adjusted success | Globalization | RRF score |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Ford | 242 | 1.36% | 1.949 | 1.127 | 3.05 | 84.76 |
| 2 | Aulton | 25 | 0.14% | 2.744 | 1.723 | 2.71 | 82.82 |
| 3 | Hyundai Motor Group | 303 | 1.71% | 1.413 | 1.262 | 2.41 | 82.45 |
| 4 | Toyota | 230 | 1.30% | 1.234 | 1.214 | 2.79 | 81.43 |
| 5 | Huawei | 11 | 0.06% | 3.187 | 1.781 | 2.36 | 81.24 |
| 6 | ABB | 54 | 0.30% | 1.083 | 1.150 | 3.31 | 75.82 |
| 7 | Honda | 140 | 0.79% | 1.367 | 1.192 | 2.55 | 74.44 |
| 8 | State Grid | 701 | 3.95% | 1.051 | 1.133 | 1.02 | 71.97 |
| 9 | MAHLE | 13 | 0.07% | 1.457 | 0.971 | 2.77 | 71.49 |
| 10 | BYD | 124 | 0.70% | 1.052 | 1.692 | 1.72 | 71.47 |
| 11 | Volkswagen | 82 | 0.46% | 0.832 | 1.496 | 1.78 | 68.02 |
| 12 | Siemens | 184 | 1.04% | 0.651 | 0.750 | 2.29 | 65.89 |
| 13 | BMW | 151 | 0.85% | 0.711 | 1.088 | 1.93 | 64.85 |
| 14 | Geely | 23 | 0.13% | 0.921 | 1.486 | 1.00 | 63.72 |
| 15 | Bosch | 142 | 0.80% | 0.591 | 0.381 | 1.96 | 61.94 |
| 16 | Mercedes-Benz | 177 | 1.00% | 0.367 | 0.060 | 1.12 | 60.55 |
| 17 | Guangdong Power Grid | 20 | 0.11% | 0.957 | 0.783 | 1.05 | 58.71 |

| Indicator | Toyota value | Rank |
| --- | --- | --- |
| Volume | 1.30% | 4 |
| Influence | 1.234 | 7 |
| Success | 1.214 | 7 |
| Globalization | 2.790 | 3 |

The next higher-ranked firm is Hyundai Motor Group, 1.03 score points above Toyota.

## F. Robustness and interpretation
| Sequential specification (all exclude client brands) | Eligible firms | Toyota rank |
| --- | --- | --- |
| Original shortlist; separate; 20 families; raw success | 11 | 2 |
| Merge Kia under Hyundai | 10 | 2 |
| Lower gate to 10 | 12 | 2 |
| Add five benchmark firms | 17 | 1 |
| Office-year-adjusted success (main) | 17 | 4 |

| Sensitivity scope | Minimum rank | Maximum rank | Specifications |
| --- | --- | --- | --- |
| changed cohort/specification | 1 | 6 | 35 |
| fixed primary | 1 | 6 | 26 |

The conditional family bootstrap has 300/300 valid draws for Toyota, mean rank 3.82, 95% percentile rank interval 2.00–6.00, observed rank range 1–8, and top-three frequency 35.0%.

| Firm | Confirmed self / all pairs (lower bound) | Unresolved share | Main rank | Non-self upper-bound rank | Confirmed external lower-bound rank |
| --- | --- | --- | --- | --- | --- |
| Ford | 11.67% | 28.57% | 1 | 1 | 1 |
| Toyota | 21.16% | 22.93% | 4 | 4 | 5 |

The primary score includes same-firm citations. The upper non-self bound subtracts confirmed self-citations; the lower external bound uses confirmed external pairs only. Unknown ownership remains unresolved. The 32 factorial specifications use published ranks on common canonical ids, not re-ranked indicators on the restricted subset; the Hyundai id changes portfolio when separated. Weight scenarios, leave-one-out, mean vs RRF, alternative CPC and citation windows, fractional volume, raw/application-weighted grants, quadrilateral and blocking as a fifth indicator are diagnostics. Toyota's blocking-fifth rank is 5. Blocking X/I categories describe search-report relevance, not legal exclusion or current blocking rights.

## G. Unscored entities and limitations
| Firm | Historical families | Reason |
| --- | --- | --- |
| Toyota Industries | 37 | client brand: not ranked as a competitor |
| China FAW | 6 | fewer than 10 families |
| Toyota Home | 4 | fewer than 10 families; client brand: not ranked as a competitor |
| CATL | 2 | fewer than 10 families |
| Toyota Research Institute | 1 | fewer than 10 families; client brand: not ranked as a competitor |
| FAW Toyota | 0 | fewer than 10 families; influence_coverage; success_coverage; globalization_coverage; missing indicator; client brand: not ranked as a competitor |
| Tianjin FAW Toyota | 0 | fewer than 10 families; influence_coverage; success_coverage; globalization_coverage; missing indicator; client brand: not ranked as a competitor |

Historical family coverage does not guarantee precise estimation for small portfolios. The confirmed self-citation share is a lower bound, applicant ownership is not exhaustive, publication years are annual rather than exact dates, and the five-year cohort is right-censored by the 2025 cutoff. Office-year normalization addresses filing mix, not pending-versus-refused status or strategic filing motives. The separate 2016–2019 three-year scenario is not a comparable Magic Quadrant score.

## H. Reproducibility and handover
`src/present_score.py` implements the reusable score, eligibility and deterministic conditional bootstrap. `tests/test_present_score.py` contains hand-computed and invariance tests. `validation/verify_step3.py` independently recalculates exported indicators and checks the family mapping, scenarios, bootstrap and handover. The notebook runs with `USE_CACHE=False` by default, outputs to `outputs/step3/`, and generates this appendix, slides, the registry and one final handover ZIP from the current run. See `README_STEP3.md`. The raw first-publication year permits Step 4 to include 2026; its default recent cohort is full years 2024–2025, with CPC extraction extended through the partial publication year 2026. For a historical backtest use information available at the corresponding date.

## References
- Course Kickoff, Step 3 and bibliography (p. 26); Tutorial 40 §§4–10; Theory 4 and 5.
- Hall, B. H., Jaffe, A. B., & Trajtenberg, M. (2001). The NBER patent citation data file: Lessons, insights and methodological tools. NBER Working Paper 8498. https://doi.org/10.3386/w8498
- Hall, B. H., Jaffe, A., & Trajtenberg, M. (2005). Market value and patent citations. *The RAND Journal of Economics*, 36(1), 16–38. https://www.jstor.org/stable/1593752
- Ernst, H. (1998). Patent portfolios for strategic R&D planning. *Journal of Engineering and Technology Management*, 15(4), 279–308. https://doi.org/10.1016/S0923-4748(98)00018-6
- Guellec, D., & van Pottelsberghe de la Potterie, B. (2000). Applications, grants and the value of patent. *Economics Letters*, 69(1), 109–114. https://doi.org/10.1016/S0165-1765(00)00265-2
- Harhoff, D., Scherer, F. M., & Vopel, K. (2003). Citations, family size, opposition and the value of patent rights. *Research Policy*, 32(8), 1343–1363. https://doi.org/10.1016/S0048-7333(02)00124-5
- Squicciarini, M., Dernis, H., & Criscuolo, C. (2013). Measuring patent quality: Indicators of technological and economic value. OECD STI Working Papers 2013/03. https://doi.org/10.1787/5k4522wkw1r8-en
- OECD/European Union/EC-JRC (2008), *Handbook on Constructing Composite Indicators: Methodology and User Guide*. https://doi.org/10.1787/9789264043466-en
- DPMA, Examination and Grant (seven-year examination-request deadline): https://www.dpma.de/en/protect/patents/examination-and-grant
- EPO, PATSTAT release information: https://www.epo.org/en/about-us/observatory-patents-and-technology/observatory-tools/patstat/latest
