from __future__ import annotations

import pandas as pd
import pytest

from src.run_experiments import (
    FEATURES,
    ID_COLUMNS,
    TARGET,
    dataset_audit,
    duplicate_signature_groups,
    feature_signature_groups,
    load_and_validate,
    make_splits,
    make_5x2_splits,
    statistical_analysis,
)


def tiny_frame() -> pd.DataFrame:
    rows = []
    # Three classes, repeated feature signatures, and distinct FlowIDs.
    for label, base in [("normal", 0), ("blackhole", 10), ("sybil", 20)]:
        for i in range(10):
            row = {name: float(base + i) for name in FEATURES}
            row.update({
                "FlowID": f"flow-{label}-{i}",
                "SrcAddr": "10.0.0.1",
                "SrcPort": 1000,
                "DstAddr": "10.0.0.2",
                "DstPort": 2000,
                "Protocol": "UDP",
                TARGET: label,
            })
            rows.append(row)
    frame = pd.DataFrame(rows)
    # Duplicate one full feature/label row with a distinct FlowID.
    duplicate = frame.iloc[[0]].copy()
    duplicate.loc[:, "FlowID"] = "flow-duplicate"
    return pd.concat([frame, duplicate], ignore_index=True)


def test_signatures_ignore_flow_id_but_preserve_label():
    frame = tiny_frame()
    assert duplicate_signature_groups(frame).iloc[0] == duplicate_signature_groups(frame).iloc[-1]
    assert feature_signature_groups(frame).iloc[0] == feature_signature_groups(frame).iloc[-1]


def test_grouped_split_has_no_predictor_signature_overlap():
    frame = tiny_frame()
    protocol, part, train_idx, test_idx, grouped = make_splits(frame)[1]
    assert protocol == "duplicate_group_heldout"
    assert grouped is True
    train = set(feature_signature_groups(part.iloc[train_idx]))
    test = set(feature_signature_groups(part.iloc[test_idx]))
    assert train.isdisjoint(test)


def test_deduplicated_protocol_removes_flowid_duplicates():
    protocol, part, train_idx, test_idx, grouped = make_splits(tiny_frame())[2]
    assert protocol == "deduplicated_stratified"
    assert part.drop(columns=["FlowID"]).duplicated().sum() == 0
    assert grouped is False


def test_dataset_audit_reports_identifier_exclusion_and_hash():
    report = dataset_audit(tiny_frame(), "a" * 64)
    assert report["sha256"] == "a" * 64
    assert report["identifier_columns_excluded_from_models"] == ID_COLUMNS
    assert report["rows"] == 31
    assert report["exact_duplicate_rows_ignoring_FlowID"] == 1


def test_load_and_validate_rejects_missing_schema(tmp_path):
    path = tmp_path / "incomplete.csv"
    pd.DataFrame({"label": ["normal"]}).to_csv(path, index=False)
    with pytest.raises(ValueError, match="schema mismatch"):
        load_and_validate(path)

def test_predictor_signature_ignores_flow_and_endpoint_identifiers():
    frame = tiny_frame()
    altered = frame.iloc[[0]].copy()
    altered.loc[:, "FlowID"] = "different-flow"
    altered.loc[:, "SrcAddr"] = "10.9.9.9"
    altered.loc[:, "SrcPort"] = 54321
    altered.loc[:, "DstAddr"] = "10.8.8.8"
    altered.loc[:, "DstPort"] = 443
    altered.loc[:, TARGET] = "sybil"
    combined = pd.concat([frame.iloc[[0]], altered], ignore_index=True)
    signatures = feature_signature_groups(combined)
    assert signatures.iloc[0] == signatures.iloc[1]


def test_grouped_split_has_no_operational_predictor_overlap():
    frame = tiny_frame()
    _, part, train_idx, test_idx, grouped = make_splits(frame)[1]
    assert grouped is True
    train = set(feature_signature_groups(part.iloc[train_idx]))
    test = set(feature_signature_groups(part.iloc[test_idx]))
    assert train.isdisjoint(test)


def test_make_splits_accepts_distinct_reproducible_seeds():
    frame = tiny_frame()
    first = make_splits(frame, seed=11)
    second = make_splits(frame, seed=21)
    assert len(first) == len(second) == 3
    # Each generated grouped partition must preserve the no-overlap invariant.
    for split in (first[1], second[1]):
        _, part, train_idx, test_idx, grouped = split
        assert grouped is True
        assert set(feature_signature_groups(part.iloc[train_idx])).isdisjoint(
            set(feature_signature_groups(part.iloc[test_idx]))
        )


def test_five_by_two_splits_keep_predictor_groups_disjoint():
    frame = tiny_frame()
    splits = make_5x2_splits(frame, seed=42)
    assert len(splits) == 6
    for protocol, part, train_idx, test_idx, grouped, fold in splits:
        assert fold in (1, 2)
        if grouped:
            train = set(feature_signature_groups(part.iloc[train_idx]))
            test = set(feature_signature_groups(part.iloc[test_idx]))
            assert train.isdisjoint(test)


def test_statistical_analysis_reports_5x2cv_tests_and_holm_adjustment():
    rows = []
    protocols = [
        "row_stratified_5x2cv",
        "predictor_group_heldout_5x2cv",
        "deduplicated_5x2cv",
    ]
    models = ["DummyMostFrequent", "LogisticRegression", "DecisionTree",
              "RandomForest", "HistGradientBoosting"]
    for repeat in range(1, 6):
        for fold in (1, 2):
            for protocol in protocols:
                for idx, model in enumerate(models):
                    rows.append({
                        "repeat": repeat, "fold": fold, "protocol": protocol,
                        "model": model,
                        "accuracy": 0.70 + idx * 0.03 + repeat * 0.001 + fold * 0.0001,
                    })
    result = statistical_analysis(pd.DataFrame(rows))
    assert result["method"] == "Dietterich 5x2cv paired t-test"
    assert len(result["comparisons"]) == 12
    assert all(x["n_repetitions"] == 5 for x in result["comparisons"])
    assert all("p_value_holm" in x for x in result["comparisons"])
