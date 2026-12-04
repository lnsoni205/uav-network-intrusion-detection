"""Reproducible leakage audit and model comparison for UAVIDS-2025.

Downloads the dataset at runtime. Does not commit the dataset to this repository.
The FlowID-only model is a diagnostic leakage probe, never a valid IDS candidate.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import sys
import time
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score, balanced_accuracy_score, classification_report,
    confusion_matrix, f1_score, precision_score, recall_score,
)
from sklearn.model_selection import StratifiedGroupKFold, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier
from scipy.stats import wilcoxon

DATA_URL = "https://zenodo.org/records/15336998/files/UAVIDS-2025.csv?download=1"
DATASET_DOI = "10.5281/zenodo.15336998"
TARGET = "label"
ID_COLUMNS = ["FlowID", "SrcAddr", "SrcPort", "DstAddr", "DstPort", "Protocol"]
FEATURES = [
    "FlowDuration/s", "TxPackets", "RxPackets", "LostPackets", "TxBytes",
    "RxBytes", "TxPacketRate/s", "RxPacketRate/s", "TxByteRate/s",
    "RxByteRate/s", "MeanDelay/s", "MeanJitter/s", "Throughput/Kbps",
    "MeanPacketSize", "PacketDropRate", "AverageHopCount",
]
SEED = 42
SEEDS = [11, 21, 31, 42, 52, 63, 73, 84, 95, 106]


def download_dataset(path: Path) -> str:
    import urllib.request
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        request = urllib.request.Request(DATA_URL, headers={"User-Agent": "UAV-IDS-Research/1.0"})
        with urllib.request.urlopen(request, timeout=120) as response, path.open("wb") as out:
            while True:
                chunk = response.read(1024 * 1024)
                if not chunk:
                    break
                out.write(chunk)
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    return digest


def load_and_validate(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path)
    required = set(FEATURES + ID_COLUMNS + [TARGET])
    missing = required.difference(df.columns)
    if missing:
        raise ValueError(f"Dataset schema mismatch; missing columns: {sorted(missing)}")
    if df[TARGET].isna().any():
        raise ValueError("Target contains missing values; resolve and document before training.")
    return df


def duplicate_signature_groups(df: pd.DataFrame) -> pd.Series:
    # Exact duplicate records, ignoring the unique FlowID but retaining the label.
    signature = df.drop(columns=["FlowID"])
    return pd.util.hash_pandas_object(signature, index=False).astype("uint64")


def feature_signature_groups(df: pd.DataFrame) -> pd.Series:
    # Group on exactly the operational model inputs, not endpoint identifiers.
    # This prevents the same predictor vector crossing train/test even when
    # SrcAddr, ports, FlowID, or labels differ.
    signature = df[FEATURES]
    return pd.util.hash_pandas_object(signature, index=False).astype("uint64")


def dataset_audit(df: pd.DataFrame, sha256: str) -> dict:
    groups = duplicate_signature_groups(df)
    labels = df[TARGET].value_counts(dropna=False).to_dict()
    class_runs = int((df[TARGET].ne(df[TARGET].shift())).sum())
    feature_cardinality = {c: int(df[c].nunique(dropna=False)) for c in df.columns}
    duplicate_mask = df.drop(columns=["FlowID"]).duplicated(keep="first")
    return {
        "dataset_name": "UAVIDS-2025",
        "dataset_doi": DATASET_DOI,
        "source_url": DATA_URL,
        "sha256": sha256,
        "rows": int(len(df)),
        "columns": int(len(df.columns)),
        "column_names": list(df.columns),
        "class_counts": {str(k): int(v) for k, v in labels.items()},
        "class_run_count_in_file_order": class_runs,
        "exact_duplicate_rows_ignoring_FlowID": int(duplicate_mask.sum()),
        "unique_feature_label_signatures_ignoring_FlowID": int(groups.nunique()),
        "unique_predictor_signatures_ignoring_FlowID_and_label": int(feature_signature_groups(df).nunique()),
        "conflicting_predictor_signatures_with_multiple_labels": int(
            df.assign(_signature=feature_signature_groups(df).to_numpy())
              .groupby("_signature")[TARGET].nunique().gt(1).sum()
        ),
        "feature_unique_counts": feature_cardinality,
        "constant_columns": [c for c, n in feature_cardinality.items() if n == 1],
        "identifier_columns_excluded_from_models": ID_COLUMNS,
        "numeric_features_used": FEATURES,
        "notes": [
            "File order and FlowID are not treated as timestamps.",
            "FlowID-only model is a leakage diagnostic, not a valid deployment model.",
            "Duplicates are grouped using all columns except FlowID."
        ],
    }


def build_models(seed: int = SEED):
    return {
        "DummyMostFrequent": DummyClassifier(strategy="most_frequent"),
        "LogisticRegression": Pipeline([
            ("scale", StandardScaler()),
            ("model", LogisticRegression(max_iter=1500, class_weight="balanced", n_jobs=-1)),
        ]),
        "DecisionTree": DecisionTreeClassifier(
            max_depth=18, min_samples_leaf=2, class_weight="balanced", random_state=seed
        ),
        "RandomForest": RandomForestClassifier(
            n_estimators=200, max_depth=20, min_samples_leaf=1,
            class_weight="balanced_subsample", n_jobs=-1, random_state=SEED
        ),
        "HistGradientBoosting": HistGradientBoostingClassifier(
            max_iter=150, learning_rate=0.08, max_leaf_nodes=31,
            l2_regularization=0.1, random_state=SEED
        ),
    }


def make_splits(df: pd.DataFrame, seed: int = SEED):
    y = df[TARGET]
    idx = np.arange(len(df))

    row_train, row_test = train_test_split(
        idx, test_size=0.20, random_state=seed, stratify=y
    )

    groups = feature_signature_groups(df).to_numpy()
    cv = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=SEED)
    grouped_train, grouped_test = next(cv.split(np.zeros(len(df)), y, groups))

    dedup = df.drop_duplicates(subset=[c for c in df.columns if c != "FlowID"], keep="first")
    dedup_idx = np.arange(len(dedup))
    dedup_train, dedup_test = train_test_split(
        dedup_idx, test_size=0.20, random_state=SEED, stratify=dedup[TARGET]
    )

    return [
        ("row_stratified", df, row_train, row_test, False),
        ("duplicate_group_heldout", df, grouped_train, grouped_test, True),
        ("deduplicated_stratified", dedup, dedup_train, dedup_test, False),
    ]


def evaluate_model(name: str, model, X_train, X_test, y_train, y_test, out_dir: Path, protocol: str, seed: int = SEED, save_artifacts: bool = True):
    start = time.perf_counter()
    model.fit(X_train, y_train)
    fit_seconds = time.perf_counter() - start

    # Warm-up, then repeated batches for less noisy throughput timing.
    sample = X_test.iloc[: min(2048, len(X_test))]
    model.predict(sample.iloc[: min(32, len(sample))])
    timings = []
    for _ in range(7):
        t0 = time.perf_counter()
        model.predict(sample)
        timings.append(time.perf_counter() - t0)
    median_batch_seconds = float(np.median(timings))
    latency_ms_per_record = median_batch_seconds * 1000 / max(1, len(sample))

    y_pred = model.predict(X_test)
    labels = sorted(pd.unique(pd.concat([y_train, y_test], ignore_index=True)).tolist())
    report = classification_report(
        y_test, y_pred, labels=labels, output_dict=True, zero_division=0
    )

    model_size = None
    if save_artifacts:
        model_dir = out_dir / "models"
        model_dir.mkdir(parents=True, exist_ok=True)
        model_path = model_dir / f"{protocol}__{name}.joblib"
        joblib.dump(model, model_path, compress=3)
        model_size = int(model_path.stat().st_size)
        cm = confusion_matrix(y_test, y_pred, labels=labels)
        pd.DataFrame(cm, index=labels, columns=labels).to_csv(
            out_dir / f"confusion__{protocol}__{name}.csv"
        )

    return {
        "seed": int(seed),
        "protocol": protocol,
        "model": name,
        "train_records": int(len(X_train)),
        "test_records": int(len(X_test)),
        "accuracy": float(accuracy_score(y_test, y_pred)),
        "balanced_accuracy": float(balanced_accuracy_score(y_test, y_pred)),
        "macro_precision": float(precision_score(y_test, y_pred, average="macro", zero_division=0)),
        "macro_recall": float(recall_score(y_test, y_pred, average="macro", zero_division=0)),
        "macro_f1": float(f1_score(y_test, y_pred, average="macro", zero_division=0)),
        "weighted_f1": float(f1_score(y_test, y_pred, average="weighted", zero_division=0)),
        "fit_seconds": float(fit_seconds),
        "median_batch_latency_ms_per_record": latency_ms_per_record,
        "benchmark_batch_size": int(len(sample)),
        "model_file_bytes": model_size,
        "per_class": report,
    }


def holm_adjust(p_values):
    p = np.asarray(p_values, dtype=float)
    order = np.argsort(p)
    adjusted = np.empty(len(p), dtype=float)
    running = 0.0
    for rank, idx in enumerate(order):
        running = max(running, min(1.0, (len(p) - rank) * p[idx]))
        adjusted[idx] = running
    return adjusted.tolist()


def statistical_analysis(frame: pd.DataFrame) -> dict:
    protocols = ["row_stratified", "duplicate_group_heldout", "deduplicated_stratified"]
    comparisons, raw_p = [], []
    for model in sorted(frame["model"].unique()):
        subset = frame[frame["model"] == model]
        for i, left in enumerate(protocols):
            for right in protocols[i + 1:]:
                a = subset[subset.protocol == left].set_index("seed")["macro_f1"]
                b = subset[subset.protocol == right].set_index("seed")["macro_f1"]
                paired = pd.concat([a, b], axis=1, join="inner").dropna()
                diffs = paired.iloc[:, 0].to_numpy() - paired.iloc[:, 1].to_numpy()
                if len(diffs) >= 2 and not np.allclose(diffs, 0):
                    test = wilcoxon(paired.iloc[:, 0], paired.iloc[:, 1],
                                    alternative="two-sided", method="auto")
                    stat, pval = float(test.statistic), float(test.pvalue)
                else:
                    stat, pval = 0.0, 1.0
                comparisons.append({
                    "model": model, "protocol_a": left, "protocol_b": right,
                    "n_paired_seeds": int(len(diffs)),
                    "mean_difference_a_minus_b": float(np.mean(diffs)),
                    "median_difference_a_minus_b": float(np.median(diffs)),
                    "wilcoxon_statistic": stat, "p_value_raw": pval,
                })
                raw_p.append(pval)
    adjusted = holm_adjust(raw_p)
    for item, p_adj in zip(comparisons, adjusted):
        item["p_value_holm"] = float(p_adj)
        item["significant_holm_0_05"] = bool(p_adj < 0.05)
    return {
        "method": "paired two-sided Wilcoxon signed-rank across matched random seeds",
        "multiple_comparison_correction": "Holm-Bonferroni across all model × protocol-pair tests",
        "alpha": 0.05, "comparisons": comparisons,
        "interpretation_warning": (
            "Exploratory resampling comparisons on one benchmark. Seed-specific test sets "
            "overlap and are not independent datasets; p-values are not confirmatory "
            "population-level evidence. Scenario-level or external validation is needed."
        ),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--csv", type=Path, default=Path("data/raw/UAVIDS-2025.csv"))
    parser.add_argument("--output", type=Path, default=Path("outputs/latest"))
    args = parser.parse_args()

    sha256 = download_dataset(args.csv)
    df = load_and_validate(args.csv)
    args.output.mkdir(parents=True, exist_ok=True)
    audit = dataset_audit(df, sha256)
    (args.output / "dataset_audit.json").write_text(json.dumps(audit, indent=2), encoding="utf-8")

    records = []
    for seed in SEEDS:
        for protocol, part, train_idx, test_idx, grouped in make_splits(df, seed):
            X_train, X_test = part.iloc[train_idx][FEATURES], part.iloc[test_idx][FEATURES]
            y_train, y_test = part.iloc[train_idx][TARGET], part.iloc[test_idx][TARGET]
            for model_name, model in build_models(seed).items():
                result = evaluate_model(
                    model_name, model, X_train, X_test, y_train, y_test,
                    args.output, protocol, seed, save_artifacts=(seed == SEED)
                )
                if grouped:
                    train_groups = set(feature_signature_groups(part.iloc[train_idx]).tolist())
                    test_groups = set(feature_signature_groups(part.iloc[test_idx]).tolist())
                    result["predictor_signature_overlap"] = len(train_groups.intersection(test_groups))
                records.append(result)

    # FlowID-only diagnostic repeated over the same seeds; never an operational baseline.
    leakage_records = []
    for seed in SEEDS:
        f_train, f_test = train_test_split(
            np.arange(len(df)), test_size=0.20, random_state=seed, stratify=df[TARGET]
        )
        probe = DecisionTreeClassifier(max_depth=12, random_state=seed)
        probe.fit(df.iloc[f_train][["FlowID"]], df.iloc[f_train][TARGET])
        pred = probe.predict(df.iloc[f_test][["FlowID"]])
        leakage_records.append({
            "seed": seed,
            "accuracy": float(accuracy_score(df.iloc[f_test][TARGET], pred)),
            "macro_f1": float(f1_score(df.iloc[f_test][TARGET], pred, average="macro")),
        })

    flat = [{k: v for k, v in r.items() if k != "per_class"} for r in records]
    frame = pd.DataFrame(flat)
    frame.to_csv(args.output / "metrics_by_seed.csv", index=False)
    frame.to_csv(args.output / "metrics_summary.csv", index=False)
    (args.output / "metrics_detailed.json").write_text(json.dumps(records, indent=2), encoding="utf-8")

    metrics = ["accuracy", "balanced_accuracy", "macro_precision", "macro_recall",
               "macro_f1", "weighted_f1", "fit_seconds",
               "median_batch_latency_ms_per_record", "model_file_bytes"]
    aggregate = frame.groupby(["protocol", "model"])[metrics].agg(["mean", "std", "median"])
    aggregate.columns = [f"{metric}_{stat}" for metric, stat in aggregate.columns]
    aggregate.reset_index().to_csv(args.output / "metrics_aggregate.csv", index=False)

    stats = statistical_analysis(frame)
    (args.output / "statistical_analysis.json").write_text(json.dumps(stats, indent=2), encoding="utf-8")
    (args.output / "flowid_leakage_probe.json").write_text(json.dumps({
        "purpose": "diagnostic_only_not_valid_model", "feature": "FlowID",
        "n_seeds": len(SEEDS), "seed_results": leakage_records,
        "accuracy_mean": float(np.mean([x["accuracy"] for x in leakage_records])),
        "accuracy_sd": float(np.std([x["accuracy"] for x in leakage_records], ddof=1)),
        "macro_f1_mean": float(np.mean([x["macro_f1"] for x in leakage_records])),
        "macro_f1_sd": float(np.std([x["macro_f1"] for x in leakage_records], ddof=1)),
        "warning": "FlowID must not be used as an operational feature."
    }, indent=2), encoding="utf-8")

    environment = {
        "python": sys.version, "platform": platform.platform(),
        "scikit_learn": sklearn.__version__, "pandas": pd.__version__,
        "numpy": np.__version__, "scipy": __import__("scipy").__version__,
        "seeds": SEEDS, "n_seeds": len(SEEDS), "protocols": 3,
        "classifiers": 5, "total_model_fits": len(records),
        "statistical_test": "paired Wilcoxon signed-rank with Holm-Bonferroni correction",
    }
    (args.output / "environment.json").write_text(json.dumps(environment, indent=2), encoding="utf-8")
    print(json.dumps({
        "audit": audit, "environment": environment,
        "aggregate_metrics": str(args.output / "metrics_aggregate.csv"),
        "statistical_analysis": str(args.output / "statistical_analysis.json"),
    }, indent=2))


if __name__ == "__main__":
    main()
