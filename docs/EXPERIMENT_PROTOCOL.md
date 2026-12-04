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
