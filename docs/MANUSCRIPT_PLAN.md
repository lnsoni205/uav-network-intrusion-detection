# Six-page manuscript plan

## Mandatory submission constraints
- Target length: no more than six pages in the final publisher/conference template, including figures, tables and references unless the venue explicitly states otherwise.
- References: at least 30 verified scholarly sources; target 30–35 high-relevance references.
- Template: use the exact official template and page-count rules of the selected venue. IEEE two-column format is a working layout only until a venue is selected.
- No fabricated citations, DOIs, metrics, datasets, hardware tests or author contributions.

## Working title
Duplicate-Aware Evaluation of Machine-Learning Baselines for UAV Network Intrusion Detection

## Proposed six-page allocation
| Section | Target space |
|---|---:|
| Title, abstract, keywords | 0.35 page |
| 1. Introduction and contributions | 0.65 page |
| 2. Related work | 0.65 page |
| 3. Dataset and leakage audit | 0.75 page |
| 4. Evaluation methodology | 1.00 page |
| 5. Results and discussion | 1.25 pages |
| 6. Conclusion and limitations | 0.35 page |
| References (30–35 sources) | 1.00 page |
| **Total** | **6.00 pages** |

This is a planning budget, not a guarantee: actual pagination depends on the target venue's template, font, margins, tables and reference style. Adjust section lengths after selecting the venue.

## Core contribution
A protocol-focused empirical comparison of row-stratified, predictor-signature-group-held-out and deduplicated evaluation on UAVIDS-2025, explicitly separating an identifier-only leakage diagnostic from valid IDS features and reporting both predictive quality and computational cost.

## Required results before drafting claims
1. Verify the source schema, licence, class semantics and download hash.
2. Execute all evaluation protocols and inspect split integrity.
3. Report per-class metrics and confusion matrices, not just accuracy.
4. Verify model latency and file size with hardware/software context.
5. Discuss the limits of this single simulation-generated benchmark; do not imply physical UAV validation.
6. Complete a reference audit: each item must exist, bibliographic metadata must match its DOI/publisher record, and each citation must support the sentence where it appears.

## Reference strategy
Build a focused reference set across: UAV communication/security threat models; UAV IDS datasets and benchmark papers; machine-learning IDS evaluation; data leakage and duplicate-aware validation; group-based validation; class-imbalance-aware metrics; and lightweight/edge IDS deployment. Prioritize original peer-reviewed studies, authoritative standards and dataset provenance. Avoid padding the bibliography with weakly related citations.

## Drafting status
Do not write a results section until the experiment artefacts are generated and independently checked. The six-page and 30-reference constraints are mandatory for the final manuscript.
