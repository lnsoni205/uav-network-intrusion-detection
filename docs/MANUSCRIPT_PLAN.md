# Manuscript plan

## Provisional title
**Duplicate-Aware Evaluation of UAV Network Intrusion Detection: Quantifying Identifier Leakage and Resource-Efficient Baseline Performance**

The final title must reflect the actual completed results. This is an empirical evaluation paper, not a claim to have invented a universally superior IDS architecture.

## Research questions
- RQ1: How strongly does the FlowID field act as a label shortcut under a conventional row-level split?
- RQ2: How much overlap of identical predictor signatures occurs across conventional train/test partitions, and how does group isolation change evaluation?
- RQ3: How do compact classical ML baselines compare under row-level, duplicate-group-held-out and post-ID de-duplicated protocols?
- RQ4: What trade-offs appear between macro-F1, per-class detection, fitting time, inference latency and serialized model size?

## Planned contributions (claims contingent on evidence)
1. A reproducible audit of identifier fields, duplicate rows and feature-signature collisions in UAVIDS-2025.
2. A three-protocol evaluation comparing conventional row split, feature-signature group isolation, and de-duplication after removing FlowID.
3. A resource-aware benchmark of compact classical models using consistent evaluation partitions.
4. A careful discussion of what results on a simulation-generated dataset do and do not establish.

## Outline
1. Introduction and motivation
2. Related work and evaluation gap
3. Dataset provenance and feature audit
4. Leakage and duplicate-aware split protocols
5. Models and computational measurement
6. Experimental setup
7. Results and analysis
8. Threats to validity and limitations
9. Conclusion

## Tables and figures
- Dataset schema, class frequencies and identifier/constant-column audit.
- Duplicate and predictor-signature overlap audit.
- Protocol-by-protocol model metrics.
- Per-class precision, recall and F1.
- Confusion matrices.
- Model size and inference-latency comparison.
- FlowID-only leakage diagnostic, clearly separated from valid model comparison.

Do not write values into any table until generated from the experiment artefacts. Report the exact CSV SHA-256, Python and library versions, seed and runner hardware. CI latency is a reproducibility reference, not a real-UAV edge benchmark.

## Publication checklist
Verify the official INDIACom 2027 author template, track selection, page limits and submission steps. Confirm special-session paper routing with the organisers. Obtain author confirmation for names, affiliations, contributions, conflicts and funding. Confirm the current IEEE technical sponsorship / publication conditions; do not promise indexing.
