"""Command-line utilities for inspecting a local CSV dataset."""
from __future__ import annotations
import argparse
from pathlib import Path
import pandas as pd

def audit_csv(path: Path, target: str | None = None) -> None:
    if not path.is_file():
        raise FileNotFoundError(f"Dataset file not found: {path}")
    frame = pd.read_csv(path)
    print(f"Rows: {len(frame):,}")
    print(f"Columns: {len(frame.columns):,}")
    print("\\nColumns:")
    for col in frame.columns:
        print(f"- {col}")
    print("\\nMissing values (top 30):")
    print(frame.isna().sum().sort_values(ascending=False).head(30).to_string())
    print(f"\\nExact duplicate rows: {int(frame.duplicated().sum()):,}")
    if target:
        if target not in frame.columns:
            raise ValueError(f"Target column {target!r} not found")
        print("\\nTarget distribution:")
        print(frame[target].value_counts(dropna=False).to_string())

def main() -> None:
    parser = argparse.ArgumentParser(description="UAV intrusion dataset utilities")
    subs = parser.add_subparsers(dest="command", required=True)
    audit = subs.add_parser("audit", help="Inspect a CSV without modifying it")
    audit.add_argument("--csv", required=True, type=Path)
    audit.add_argument("--target", default=None)
    args = parser.parse_args()
    if args.command == "audit":
        audit_csv(args.csv, args.target)

if __name__ == "__main__":
    main()
