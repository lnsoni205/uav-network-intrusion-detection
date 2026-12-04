# Corrected experiment results and interpretation

## Provenance

- Dataset: UAVIDS-2025, DOI: https://doi.org/10.5281/zenodo.15336998
- Dataset SHA-256: `d50d339f68be7b23f0bf089dd438b20a1835c13182d8641220538121440164d0`
- Corrected code revision: `299e166f3dc37ab4c352eaf4c88dedd24e8a986e`
- GitHub Actions experiment run: [47282899259](https://github.com/lnsoni205/uav-network-intrusion-detection/actions/runs/47282899259) — completed successfully.
- Runtime: Python 3.11.18, scikit-learn 1.9.1, pandas 3.1.2, NumPy 2.4.6; hosted Linux x86_64 runner.
- Random seed: 42.
- Experiment artifact: `uavids-experiment-results`, artifact ID `15815239929`.
- The previous run that grouped on all non-FlowID columns is superseded. The corrected grouping hashes exactly the 16 operational model predictors.

These are results from one seeded partition per protocol. They are not repeated-seed estimates, confidence intervals, or external validation.

## Dataset audit

The downloaded CSV contains 122,171 records and 23 columns. Class counts are Normal Traffic 26,172; Blackhole Attack 26,110; Wormhole Attack 26,086; Sybil Attack 24,077; and Flooding Attack 19,726.

- Exact duplicate rows after excluding FlowID: 8,205 (6.72%).
- Unique feature-label signatures: 113,966.
- Unique operational predictor signatures (16 model features): 113,952.
- Predictor signatures associated with multiple labels: 0.
- Constant column: Protocol.
- Excluded identifiers/constant fields: FlowID, SrcAddr, SrcPort, DstAddr, DstPort, Protocol.
- Operational predictors: 16 numeric traffic/performance features.

File order and FlowID are not treated as timestamps. The dataset is simulation-generated; the audit does not establish physical UAV or field generalization.

## Experimental design

Three protocols were executed:

1. Stratified row-level 80:20 split: 97,736 train and 24,435 test records.
2. Stratified group-held-out split using StratifiedGroupKFold (five folds; one selected held-out fold): 97,737 train and 24,434 test records. Group identity is a hash of exactly the 16 operational predictor values. Train/test signature overlap: 0.
3. Exact deduplication after excluding FlowID, followed by stratified 80:20 split: 91,172 train and 22,794 test records.

Five classifiers were fitted under each protocol (15 model-protocol fits): majority dummy, logistic regression, decision tree, random forest, and histogram gradient boosting.

## Macro-F1 results

| Model | Row-stratified | Predictor-group held-out | Deduplicated |
|---|---:|---:|---:|
| Majority dummy | 0.0706 | 0.0706 | 0.0747 |
| Logistic regression | 0.8214 | 0.8179 | 0.8181 |
| Decision tree | 0.9478 | 0.9438 | 0.9423 |
| Random forest | 0.9567 | 0.9558 | 0.9554 |
| Histogram gradient boosting | 0.9571 | 0.9561 | 0.9540 |

## Full group-held-out performance

| Model | Accuracy | Balanced accuracy | Macro-F1 | Weighted F1 |
|---|---:|---:|---:|---:|
| Majority dummy | 0.2142 | 0.2000 | 0.0706 | 0.0756 |
| Logistic regression | 0.8155 | 0.8156 | 0.8179 | 0.8171 |
| Decision tree | 0.9414 | 0.9434 | 0.9438 | 0.9415 |
| Random forest | 0.9533 | 0.9555 | 0.9558 | 0.9534 |
| Histogram gradient boosting | 0.9539 | 0.9559 | 0.9561 | 0.9538 |

## Per-class results: group-held-out histogram gradient boosting

| Class | Precision | Recall | F1 | Support |
|---|---:|---:|---:|---:|
| Blackhole | 0.9540 | 0.8581 | 0.9035 | 5,222 |
| Flooding | 0.9944 | 0.9820 | 0.9881 | 3,946 |
| Normal | 0.9899 | 0.9920 | 0.9909 | 5,234 |
| Sybil | 0.9877 | 0.9973 | 0.9925 | 4,815 |
| Wormhole | 0.8646 | 0.9502 | 0.9054 | 5,217 |

## Computational cost

Inference latency was measured after warm-up using seven prediction batches of up to 2,048 records. Values below are from the hosted CI runner and are not UAV edge-device measurements.

| Model | Fit time (s) | Median latency (microseconds/record) | Compressed model size (MB) |
|---|---:|---:|---:|
| Logistic regression | 10.25 | 0.722 | 0.002 |
| Decision tree | 1.20 | 0.343 | 0.104 |
| Random forest | 27.12 | 21.268 | 23.16 |
| Histogram gradient boosting | 7.07 | 21.850 | 1.17 |

## Identifier shortcut diagnostic

A FlowID-only decision-tree diagnostic achieved accuracy 0.9315 and macro-F1 0.9353. This is deliberately not a valid IDS model and must not be presented as operational performance. It demonstrates why identifiers must be excluded from operational predictors and motivates investigation into how the dataset's flow identifiers were generated.

## Interpretation and limitations

The best group-held-out model is histogram gradient boosting (macro-F1 0.9561), closely followed by random forest (0.9558). The leading row-level and group-held-out macro-F1 values differ by about 0.10 percentage points. Deduplicated evaluation remains close. These differences are descriptive only: one fixed seed and one held-out group fold do not support statistical-significance claims.

The results do not prove that all leakage is absent. Exact predictor grouping does not ensure independence across simulation scenarios, topology configurations, seeds, capture sessions, or time. The benchmark is simulation-generated and no real-flight, edge-hardware, zero-day, or adversarial robustness claim is made.

Future work: repeat all protocols over multiple seeds and group folds; obtain scenario/run/seed metadata; perform paired prediction-level uncertainty analysis; inspect near-duplicates and feature ablations; and validate on an independent UAV dataset.

## Manuscript

A three-page formatted Word/PDF manuscript draft with tables, methodology diagram, graphs, class-wise results, and 30 references was generated separately. The six-page maximum is respected. A code DOI has not been minted: the GitHub repository is currently private. Cite the repository URL until a public, versioned Zenodo archive is created.
