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
- [x] Five repetitions of two-fold cross-validation (5×2 CV) and paired significance tests implemented (150 fits per complete run)
- [x] Holm-Bonferroni correction and explicit resampling-dependence caveat added
- [x] `CITATION.cff` added for future Zenodo software archival
- [x] CI quality gate passed
- [x] Corrected full experiment run completed successfully (15 model-protocol fits)
- [x] Corrected results, class-wise metrics and computational costs documented
- [x] Manuscript draft prepared with figures, tables and 30 references
- [ ] Target venue/template selection and final author approval
- [ ] Public versioned code archive and DOI

## Experimental design

1. Conventional stratified row-level 80:20 split.
2. Stratified group-held-out evaluation, keeping identical predictor signatures together based on exactly the 16 operational model features.
3. Exact de-duplication after excluding FlowID, followed by stratified 80:20 evaluation.
4. A FlowID-only decision-tree probe is reported separately as an invalid-feature leakage diagnostic, never as an IDS model.

Models: majority dummy, logistic regression, decision tree, random forest, and histogram gradient boosting. Metrics include accuracy, macro-F1, balanced accuracy, per-class precision/recall/F1, fit time, batch inference latency, and serialized model size.

## Corrected experiment result

The corrected run completed successfully in GitHub Actions:
- Run: [47282899259](https://github.com/lnsoni205/uav-network-intrusion-detection/actions/runs/47282899259)
- Code revision: `299e166f3dc37ab4c352eaf4c88dedd24e8a986e`
- Dataset: 122,171 rows; 23 columns; five classes.
- Exact duplicates ignoring FlowID: 8,205 (6.72%).
- Predictor-group train/test overlap: zero.
- Best group-held-out macro-F1: 0.9561 (HistGradientBoosting).
- Five classifiers × three protocols = 15 model-protocol fits.

Full metrics, per-class results, environment, limitations and interpretation are in [corrected experiment results](docs/PRELIMINARY_RESULTS.md).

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

GitHub Actions runs compilation and unit tests on pushes and pull requests. Full dataset experiments run on pushes to `main` and manual workflow dispatches; pull requests do not trigger expensive dataset downloads.

## Dataset

UAVIDS-2025, DOI: [10.5281/zenodo.15336998](https://doi.org/10.5281/zenodo.15336998), by Qingli Zeng, Abdalrahman Bashir and Farid Naït-Abdesselam. The dataset is simulation-generated using NS-3. See [dataset card](docs/DATASET_CARD.md).

## Research documentation

- [Corrected experiment results](docs/PRELIMINARY_RESULTS.md)
- [Reference ledger (35 candidate scholarly/data sources)](docs/REFERENCE_LEDGER.md)
- [Literature gap analysis](docs/LITERATURE_GAP.md)
- [Experiment protocol](docs/EXPERIMENT_PROTOCOL.md)
- [Manuscript plan](docs/MANUSCRIPT_PLAN.md)

## Software citation and DOI
A `CITATION.cff` file is included. The repository is currently private, so Zenodo GitHub integration cannot archive it until the owner makes it public, authorizes Zenodo, and enables the repository. No code DOI is claimed until Zenodo publishes the release archive.

## Reproducibility and integrity

Do not fabricate measurements, citations or DOI records. Do not claim physical UAV or edge-hardware deployment from a hosted CI runner. Report the dataset hash and machine/software environment with every run. Results should not be generalized beyond this simulation-generated benchmark without external validation.

The GitHub repository is currently private, so a public versioned Zenodo code DOI has not yet been minted. Until then, the repository URL is the code reference.
