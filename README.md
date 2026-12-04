# Duplicate-Aware Evaluation of UAV Network Intrusion Detection

A reproducible research study examining identifier leakage, duplicate-record overlap and the resource cost of compact machine-learning baselines on the UAVIDS-2025 benchmark.

## Research question
How much do identifier-based shortcuts and repeated feature records influence conventional row-level evaluation, and how do compact classifiers compare when identical predictor signatures are kept in a single partition?

## Current status
- [x] Repository scaffold and experimental protocol
- [x] Independent source-CSV structural audit
- [x] Dataset download and validation workflow
- [x] Three evaluation protocols implemented
- [x] Unit tests for signature grouping, deduplication and schema validation
- [x] Predictor grouping corrected to use exactly the 16 operational model features
- [x] CI quality gate added
- [x] Initial automated experiment run completed; preliminary artefacts reviewed
- [x] Six-page manuscript plan and minimum 30-reference requirement defined
- [ ] Literature review and manuscript finalization
- [ ] Author verification and conference submission

No new model result or publication claim is asserted until the automated run completes and the generated artefacts have been reviewed.

## Experimental design
1. Conventional stratified row-level 80:20 split.
2. Stratified group-held-out evaluation, keeping identical predictor signatures together even when labels conflict.
3. Exact de-duplication after excluding FlowID, followed by stratified 80:20 evaluation.
4. A FlowID-only decision-tree probe is reported separately as an invalid-feature leakage diagnostic, never as an IDS model.

Models: majority dummy, logistic regression, decision tree, random forest, and histogram gradient boosting. Metrics include macro-F1, balanced accuracy, per-class scores, fitting time, batch inference latency, and serialized model size.

## Quick start
```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# Linux/macOS: source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
python -m pytest -q
python -m src.run_experiments
```

The pipeline downloads UAVIDS-2025 from Zenodo to `data/raw/`. Dataset files are excluded from Git. Outputs are written to `outputs/latest/`.

## Continuous integration
GitHub Actions runs compilation and unit tests on pushes and pull requests. Full dataset experiments are run on pushes to `main` and manual workflow dispatches; pull requests do not trigger expensive dataset downloads.

## Dataset
UAVIDS-2025, DOI: [10.5281/zenodo.15336998](https://doi.org/10.5281/zenodo.15336998), by Qingli Zeng, Abdalrahman Bashir and Farid Nait-Abdesselam. The dataset is simulation-generated using NS-3.24. See [dataset card](docs/DATASET_CARD.md).

## Main research sources
- Zeng et al., 2025, UAVIDS-2025 benchmark, DOI: [10.1109/CNS66487.2025.11194990](https://doi.org/10.1109/CNS66487.2025.11194990).
- El-Shekheby and Gamal, 2026, *A Unified ML Pipeline for Multiclass Intrusion Detection Across Enterprise Network and UAV Traffic*, DOI: [10.3390/jcp6060193](https://doi.org/10.3390/jcp6060193).

See [preliminary experiment results](docs/PRELIMINARY_RESULTS.md), [reference ledger (35 sources)](docs/REFERENCE_LEDGER.md), [literature gap analysis](docs/LITERATURE_GAP.md), [experiment protocol](docs/EXPERIMENT_PROTOCOL.md), and [manuscript plan](docs/MANUSCRIPT_PLAN.md). The final manuscript is constrained to six pages maximum and at least 30 verified scholarly references.

## Reproducibility and integrity
Do not fabricate measurements, citations or DOI records. Do not claim physical UAV or edge-hardware deployment from a hosted CI runner. Report the dataset hash and machine/software environment with every run. Results should not be generalized beyond this simulated benchmark without external validation.
