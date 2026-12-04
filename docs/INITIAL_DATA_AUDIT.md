# Initial independent data audit (source inspection)

Date: 2026-12-04

Source CSV: `QingliZeng/UAV--IDS2025/data/UAVIDS-2025.csv` (public source repository). The raw file was read directly through the connected GitHub source integration; it was not added to this repository.

Observed:
- 122,171 data rows; 23 columns (22 features + label).
- Class counts: Normal Traffic 26,172; Blackhole Attack 26,110; Wormhole Attack 26,086; Sybil Attack 24,077; Flooding Attack 19,726.
- 8,205 rows are duplicates after excluding FlowID; 113,966 distinct feature/label signatures remain.
- Protocol has one unique value.
- SrcPort and DstPort each have two unique values.
- FlowID is sequential from 1 to 122,171.
- Labels appear in contiguous blocks and later interleaved runs in the file. File order is therefore not a valid substitute for timestamp metadata.

This audit is an initial inspection, not the final workflow-generated run. It does not claim model accuracy. Re-run `python -m src.run_experiments` to create the machine-readable SHA-256-bound audit report.

## Important inference
The documented FlowID shortcut and repeated feature/label records make random row-level evaluation vulnerable to optimistic results. The study will compare row-stratified, duplicate-group-held-out and de-duplicated protocols. This is a protocol comparison on a simulated dataset, not evidence of real-world generalization.
