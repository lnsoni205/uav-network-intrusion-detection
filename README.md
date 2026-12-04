# Leakage-Aware and Resource-Efficient Intrusion Detection for UAV Networks

Research code for a reproducible investigation of lightweight intrusion detection in UAV communication networks.

## Research objective
Study data leakage and duplicate-record bias; compare compact classifiers with transparent baselines; evaluate per-class predictive performance and computational cost. Any generalization claim must be supported by independent groups/domains in the verified dataset.

## Status
Initial research scaffold. Dataset provenance, schema, split policy, trained models and empirical results are not yet verified or completed. No performance result is claimed.

## Quick start
```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS: source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
python -m src.cli --help
```

## Planned workflow
1. Verify dataset source, paper, licence, version, schema and official split guidance.
2. Inspect missing values, duplicates, identifiers, label distribution and leakage risks.
3. Choose group-aware/time-aware splits when supported by metadata.
4. Fit preprocessing only on training data.
5. Compare baselines and compact models on identical partitions.
6. Report macro-F1, balanced accuracy, per-class scores, confusion matrix, model size and hardware-qualified inference latency.
7. Save seeds, configurations, environment details, split manifests and raw metrics.

## Candidate datasets
UAVIDS-2025 and UAV-NIDD are candidates for investigation only. Their original documentation, availability, licensing, feature schema and suitability must be verified before use. This repository does not redistribute dataset files.

## Ethical reporting
Do not fabricate measurements, data, citations or DOI records. Do not claim edge deployment from desktop-only tests. Keep raw/licensed data out of Git unless redistribution is expressly permitted. Indexing and publisher DOI assignment are determined by the publisher/conference.

See [experiment protocol](docs/EXPERIMENT_PROTOCOL.md) and [manuscript plan](docs/MANUSCRIPT_PLAN.md).
