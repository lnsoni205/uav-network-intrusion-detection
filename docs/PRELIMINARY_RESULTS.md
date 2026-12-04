# Preliminary experiment results and interpretation

> **Superseded for final manuscript use:** this first run grouped rows using all non-FlowID columns. A code review found that this did not exactly match the 16 operational model predictors. The grouping implementation has since been corrected to hash only the 16 model inputs. The corrected experiment is running; replace all group-held-out results below with the corrected run before manuscript submission. Dataset audit and non-grouped protocol metrics remain useful as preliminary checks, but should also be regenerated from the corrected revision for a single consistent provenance record.\n\n## Provenance
- Workflow: GitHub Actions, run #1 (successful), experiment job completed 2026-12-04.
- Code revision: `a5b739e444e6ffbd6501aaec8a5933f31395c512`.
- Dataset: UAVIDS-2025, DOI 10.5281/zenodo.15336998.
- Dataset SHA-256: `d50d339f68be7b23f0bf089dd438b20a1835c13182d8641220538121440164d0`.
- Runtime: Python 3.11.18, scikit-learn 1.9.1, pandas 3.1.2, NumPy 2.4.6; GitHub-hosted Linux x86_64 runner.
- Seed: 42.
- Artifact: `uavids-experiment-results` (workflow artifact; expires 2027-01-03).

These are preliminary results from one seeded split per protocol, not repeated-seed estimates or external validation.

## Dataset audit
The downloaded CSV contains 122,171 rows and 23 columns. Five labels are present: Normal Traffic (26,172), Blackhole Attack (26,110), Wormhole Attack (26,086), Sybil Attack (24,077), and Flooding Attack (19,726). The audit found 8,205 exact duplicate rows when FlowID is ignored (6.72% of all rows), and 113,966 unique feature-label signatures. Protocol is constant and excluded. FlowID, source/destination addresses and ports, and Protocol were excluded from operational model features; 16 numeric traffic/performance features were retained.

The file has 8,561 contiguous label runs in file order. File order and FlowID are not validated timestamps, so this observation is not treated as temporal evidence.

## Main test-set results
Macro-F1 (higher is better):

| Model | Row-stratified | Duplicate-group held-out | Deduplicated |
|---|---:|---:|---:|
| Logistic regression | 0.8212 | 0.8272 | 0.8185 |
| Decision tree | 0.9478 | 0.9454 | 0.9423 |
| Random forest | 0.9567 | 0.9564 | 0.9554 |
| Histogram gradient boosting | 0.9571 | 0.9560 | 0.9540 |
| Majority dummy | 0.0706 | 0.0706 | 0.0747 |

For duplicate-group held-out evaluation, the reported predictor-signature overlap between training and test partitions is zero. This verifies the implemented exact-signature grouping constraint for that split.

## Additional diagnostic
A diagnostic model using FlowID alone achieved 0.9315 accuracy and 0.9353 macro-F1. This model is deliberately invalid for deployment and is not included as an IDS baseline. Its strong result is a warning that identifier/order-related fields can act as shortcuts. The operational models therefore exclude FlowID and network endpoint identifiers.

## Interpretation
1. The best row-stratified macro-F1 is 0.9571 (histogram gradient boosting); the best duplicate-group macro-F1 is 0.9564 (random forest). In this single run, exact predictor-signature grouping changes the leading models' macro-F1 only modestly.
2. Removing exact duplicates before stratified evaluation yields a best macro-F1 of 0.9554 (random forest). This is also close to the other protocols.
3. These observations do **not** establish that all leakage is absent. Exact duplicate grouping does not ensure independence across simulation scenarios, swarm configurations, seeds, capture sessions, or time periods.
4. Wormhole and Blackhole recall/F1 are weaker than the strongest classes for several models. Per-class results and confusion matrices must be inspected before making a security-performance claim.
5. The FlowID-only diagnostic suggests a serious shortcut risk in the raw file. A separate investigation should test whether FlowID encodes row order, scenario identity, or label-generation order, without treating it as a model feature.
6. The benchmark is simulation-generated. These results do not demonstrate real-world UAV deployment, zero-day detection, adversarial robustness, or edge-device performance.

## Limitations and next experiments
- Obtain scenario/run/seed/topology metadata from the dataset creators or original generation code. If unavailable, explicitly state that independent scenario-level generalization cannot be tested with the released CSV alone.
- Repeat each protocol over multiple fixed seeds and report mean and standard deviation, while preserving the same grouping rule.
- Add feature-only ablations and test label/feature consistency, constant columns, near-duplicates, and class-conditional duplicates.
- Validate model latency using repeated measurements, warm-up, and clearly stated hardware; current timings are single-run measurements on a hosted runner.
- Consider external validation on a genuinely independent UAV dataset only after feature/label compatibility is established.

## Manuscript use
These values may be used as preliminary reported results only with the above provenance and limitations. Do not describe the small differences as statistically significant. Do not claim duplicate leakage has no effect based on one split. The paper's central contribution should be framed as a reproducibility and evaluation audit, not as a novel high-accuracy IDS algorithm.
