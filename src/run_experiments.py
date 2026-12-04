"""Reproducible leakage audit and model comparison for UAVIDS-2025.

Downloads the dataset at runtime. Does not commit the dataset to this repository.
The FlowID-only model is a diagnostic leakage probe, never a valid IDS candidate.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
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
from scipy.stats import t as student_t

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
SEEDS = [11, 21, 31, 42, 52]


def download_dataset(path: Path) -> str:
    import urllib.request
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        request = urllib.request.Request(DATA_URL, headers={"User-Agent": "UAV-IDS-Research/1.0"})
        temporary = path.with_suffix(path.suffix + ".part")
        last_error = None
        for attempt in range(6):
            try:
                with urllib.request.urlopen(request, timeout=180) as response, temporary.open("wb") as out:
                    while True:
                        chunk = response.read(1024 * 1024)
                        if not chunk:
                            break
                        out.write(chunk)
                os.replace(temporary, path)
                last_error = None
                break
            except Exception as exc:
                last_error = exc
                temporary.unlink(missing_ok=True)
                if attempt < 5:
                    time.sleep(min(15 * (2 ** attempt), 120))
        if last_error is not None:
            raise RuntimeError(f"Dataset download failed after six attempts: {last_error}") from last_error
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
            class_weight="balanced_subsample", n_jobs=-1, random_state=seed
        ),
        "HistGradientBoosting": HistGradientBoostingClassifier(
            max_iter=150, learning_rate=0.08, max_leaf_nodes=31,
            l2_regularization=0.1, random_state=seed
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


def make_5x2_splits(df: pd.DataFrame, seed: int):
    """Five-by-two CV partitions for the three evaluation protocols."""
    from sklearn.model_selection import StratifiedKFold
    splits = []
    y = df[TARGET]
    row_cv = StratifiedKFold(n_splits=2, shuffle=True, random_state=seed)
    for fold, (train_idx, test_idx) in enumerate(row_cv.split(df[FEATURES], y), start=1):
        splits.append(("row_stratified_5x2cv", df, train_idx, test_idx, False, fold))

    groups = feature_signature_groups(df).to_numpy()
    group_cv = StratifiedGroupKFold(n_splits=2, shuffle=True, random_state=seed)
    for fold, (train_idx, test_idx) in enumerate(
        group_cv.split(np.zeros(len(df)), y, groups), start=1
    ):
        splits.append(("predictor_group_heldout_5x2cv", df, train_idx, test_idx, True, fold))

    dedup = df.drop_duplicates(subset=[c for c in df.columns if c != "FlowID"], keep="first")
    dedup_y = dedup[TARGET]
    dedup_cv = StratifiedKFold(n_splits=2, shuffle=True, random_state=seed)
    for fold, (train_idx, test_idx) in enumerate(
        dedup_cv.split(dedup[FEATURES], dedup_y), start=1
    ):
        splits.append(("deduplicated_5x2cv", dedup, train_idx, test_idx, False, fold))
    return splits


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
    """Dietterich 5x2cv paired t-tests: HGB vs each comparator within each protocol."""
    protocols = [
        "row_stratified_5x2cv",
        "predictor_group_heldout_5x2cv",
        "deduplicated_5x2cv",
    ]
    models = sorted(frame["model"].unique())
    reference = "HistGradientBoosting"
    comparisons, raw_p = [], []
    for protocol in protocols:
        subset = frame[frame["protocol"] == protocol]
        for comparator in [m for m in models if m != reference]:
            diffs_fold1, diffs_fold2 = [], []
            for repeat in sorted(subset["repeat"].unique()):
                a = subset[(subset.model == reference) & (subset.repeat == repeat)].set_index("fold")
                b = subset[(subset.model == comparator) & (subset.repeat == repeat)].set_index("fold")
                # Error-rate difference: reference model minus comparator.
                d1 = (1.0 - float(a.loc[1, "accuracy"])) - (1.0 - float(b.loc[1, "accuracy"]))
                d2 = (1.0 - float(a.loc[2, "accuracy"])) - (1.0 - float(b.loc[2, "accuracy"]))
                diffs_fold1.append(d1)
                diffs_fold2.append(d2)
            d1 = np.asarray(diffs_fold1, dtype=float)
            d2 = np.asarray(diffs_fold2, dtype=float)
            # Dietterich (1998): use the first fold difference as the
            # numerator, not the mean across correlated repetitions.
            # For each repetition, s_i^2 is the sum of squared deviations
            # of its two fold differences from their within-repeat mean.
            repeat_variances = (d1 - d2) ** 2 / 2.0
            numerator = float(d1[0])
            denominator = float(np.sqrt(np.mean(repeat_variances)))
            if denominator == 0:
                t_stat, p_value = (0.0, 1.0) if numerator == 0 else (float(np.sign(numerator) * 1.0e12), 0.0)
            else:
                t_stat = numerator / denominator
                p_value = float(2.0 * student_t.sf(abs(t_stat), df=5))
            comparisons.append({
                "protocol": protocol,
                "reference_model": reference,
                "comparator_model": comparator,
                "n_repetitions": int(len(d1)),
                "test": "Dietterich 5x2cv paired t-test on classification error",
                "mean_error_difference_reference_minus_comparator": numerator,
                "t_statistic": float(t_stat),
                "degrees_of_freedom": 5,
                "p_value_raw": p_value,
            })
            raw_p.append(p_value)
    adjusted = holm_adjust(raw_p)
    for item, p_adj in zip(comparisons, adjusted):
        item["p_value_holm"] = float(p_adj)
        item["significant_holm_0_05"] = bool(p_adj < 0.05)
    return {
        "method": "Dietterich 5x2cv paired t-test",
        "reference_classifier": reference,
        "outcome": "classification error (1 - accuracy)",
        "multiple_comparison_correction": "Holm-Bonferroni across 12 within-protocol classifier comparisons",
        "alpha": 0.05,
        "comparisons": comparisons,
        "interpretation_warning": (
            "The 5x2cv test compares classifiers on matched folds within each protocol. "
            "It does not test whether the three evaluation protocols are equivalent. "
            "Cross-protocol score differences are descriptive. All results remain limited "
            "to this one benchmark and do not establish independent scenario or real-flight generalization."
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
    for repeat, seed in enumerate(SEEDS, start=1):
        for protocol, part, train_idx, test_idx, grouped, fold in make_5x2_splits(df, seed):
            X_train, X_test = part.iloc[train_idx][FEATURES], part.iloc[test_idx][FEATURES]
            y_train, y_test = part.iloc[train_idx][TARGET], part.iloc[test_idx][TARGET]
            for model_name, model in build_models(seed).items():
                result = evaluate_model(
                    model_name, model, X_train, X_test, y_train, y_test,
                    args.output, protocol, seed,
                    save_artifacts=(seed == SEED and fold == 1)
                )
                result["repeat"] = repeat
                result["fold"] = fold
                if grouped:
                    train_groups = set(feature_signature_groups(part.iloc[train_idx]).tolist())
                    test_groups = set(feature_signature_groups(part.iloc[test_idx]).tolist())
                    result["predictor_signature_overlap"] = len(train_groups.intersection(test_groups))
                records.append(result)

    # FlowID-only shortcut diagnostic over five repeat seeds (one stratified 80:20 split per seed).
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
        "n_repeats": len(SEEDS), "seed_results": leakage_records,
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
        "seeds": SEEDS, "n_repeats": len(SEEDS), "folds_per_repeat": 2,
        "protocols": 3, "classifiers": 5, "total_model_fits": len(records),
        "statistical_test": "Dietterich 5x2cv paired t-test with Holm-Bonferroni correction",
    }
    (args.output / "environment.json").write_text(json.dumps(environment, indent=2), encoding="utf-8")
    print(json.dumps({
        "audit": audit, "environment": environment,
        "aggregate_metrics": str(args.output / "metrics_aggregate.csv"),
        "statistical_analysis": str(args.output / "statistical_analysis.json"),
    }, indent=2))


if __name__ == "__main__":
    main()
