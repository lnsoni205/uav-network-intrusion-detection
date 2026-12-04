# Experiment protocol

## Research questions
- RQ1: Do duplicate records, identifiers or related-flow overlap inflate random-split performance?
- RQ2: Can compact classifiers approach stronger baselines at lower computational cost?
- RQ3: Are results stable across attack classes and, only where supported by metadata, across time/devices/sessions/environments?

## Dataset verification gate
Record official dataset title/version, original paper and DOI/permanent URL, download URL/date, licence, feature definitions, label names/counts, capture topology, timestamps/group fields, official split and known limitations. Preserve original files and record hashes. Never infer fields from a dataset name.

## Leakage audit
Inspect identifiers, addresses, timestamps, session/flow IDs, scenario metadata, target-derived fields, exact/near duplicates and overlap between partitions. Decide whether each field is a legitimate inference-time feature or provenance metadata. Document exclusions and rationale.

## Splitting and preprocessing
Use fixed seeds and an untouched final test set. Group by the strongest defensible independent unit (flow/session/device/capture run) where such metadata exists. Use chronological evaluation only when timestamp semantics support it. Fit imputation, encoding, scaling and feature selection on training data only. Resample training data only. Never split duplicates or related flows across train/test.

## Baselines
After schema suitability checks: majority dummy, logistic regression, decision tree, random forest, gradient-boosted trees where available, and compact MLP. Tune on validation data only.

## Metrics
Primary: macro-F1. Also balanced accuracy, per-class precision/recall/F1, confusion matrix, weighted-F1 and accuracy. Efficiency: serialized model size, median/p95 latency with batch size and hardware, and memory if reliably measured. State machine and software details.

## Ablations and stress tests
Potential tests include feature-group ablation, identifier removal, reduced training data, class-imbalance sensitivity and group-held-out evaluation. Adversarial robustness, concept drift and real edge deployment require explicit threat models/data/hardware; do not imply them from ordinary classification.

## Reproducibility
Store config, seed, versions, data hash, split manifest, logs, metrics and model artifacts. Keep raw/licensed data out of Git unless permitted.



## Repeated-seed statistical analysis (revision 2026-12-04)

The evaluation uses five repetitions of two-fold cross-validation (5×2 CV) for each protocol: conventional stratified row splitting, predictor-signature-group-held-out splitting, and exact deduplication followed by stratified splitting. Five fixed repetition seeds are used: 11, 21, 31, 42, and 52. Each repetition produces two folds per protocol. With five classifiers, the complete design contains 5 repetitions × 2 folds × 3 protocols × 5 classifiers = 150 model fits.

Per-fold metrics are retained and mean, standard deviation, and median are reported. Within each protocol, the reference classifier (histogram gradient boosting) is compared with the other four classifiers using Dietterich's 5×2 CV paired t-test on classification error (1 − accuracy). Holm-Bonferroni correction is applied across the 12 planned comparisons (four classifier comparisons × three protocols).

The 5×2 CV test compares classifiers on matched folds within a protocol. It does not test whether the three evaluation protocols are equivalent; cross-protocol differences are descriptive. Results remain limited to one simulation-generated benchmark and do not establish independent scenario, real-flight, or external-dataset generalization.
