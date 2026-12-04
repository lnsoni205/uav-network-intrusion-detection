# Dataset card: UAVIDS-2025

## Source
- Record: https://zenodo.org/records/15336998
- Dataset DOI: https://doi.org/10.5281/zenodo.15336998
- Original paper: Q. Zeng, A. Bashir and F. Nait-Abdesselam, "UAVIDS-2025: A Benchmark Dataset for Intrusion Detection in UAV Networks Using Machine Learning Techniques," 2025 IEEE Conference on Communications and Network Security (CNS), DOI: 10.1109/CNS66487.2025.11194990.
- License shown on Zenodo record: Creative Commons Attribution 4.0 International. Verify the current record and terms before reuse.

## Dataset description from source
The dataset is generated using NS-3.24 simulation and contains 122,171 labelled flow records, 22 descriptive features and one label column. Five classes are reported: Normal Traffic, Blackhole Attack, Flooding Attack, Sybil Attack and Wormhole Attack.

## Source repository's documented caveats
The authors' benchmark repository warns that:
- FlowID must not be used as a model feature because the CSV ordering leaks class information.
- Protocol is constant and source/destination addresses and ports are identifier/scenario-specific.
- 8,205 exact duplicate rows remain after excluding FlowID.
- Their reference protocol uses a stratified 80:20 split with seed 42 and 16 numeric operational features.

## Reproducibility policy
The workflow downloads the CSV at run time; raw dataset files are not stored in this repository. The workflow records the SHA-256 hash used for each experiment. The experiment audit independently recounts duplicates, class frequencies and feature cardinalities. If the source file changes, results must be treated as a different dataset version.

## Limitations
The dataset is simulation-generated. Results cannot by themselves establish performance on physical UAV networks or real operational traffic. Do not claim hardware edge deployment based only on GitHub-hosted CI timing.
