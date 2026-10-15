# Production Analysis & Empirical Methodology Package

**Directory:** `/Users/soumil/Desktop/SciFair2026-27/analysis`  
**Standard:** Rigorous, Leakage-Free, Negative-Result Quantum Information Science

---

## 1. Directory Contents

- [`forecasting_schema.py`](file:///Users/soumil/Desktop/SciFair2026-27/analysis/forecasting_schema.py):
  Strict data schema defining valid physical observations. Enforces unique `(backend, timestamp, qubit)` identity, deduplication verification, and explicitly rejects legacy artifacts (e.g. globally broadcast `bell_fidelity` scalars, synthetic `Macro_State` cluster labels).

- [`forecasting_pipeline.py`](file:///Users/soumil/Desktop/SciFair2026-27/analysis/forecasting_pipeline.py):
  Complete, leakage-free continuous calibration forecasting pipeline.
  - Groups strictly by `(backend, qubit)`.
  - Generates future predictions for the same physical qubit at horizon $h \in \{1, 2, 3\}$.
  - Partitions snapshots chronologically at the snapshot level (60% train, 20% validation, 20% test) with zero timestamp sharing.
  - Fits all scalers, imputers, and models strictly on the training partition.
  - Implements **LOCF (Last Observation Carried Forward / Persistence)** as the mandatory baseline.
  - Evaluates continuous drift via MAE and RMSE with snapshot-clustered bootstrap standard errors.

- [`benchmark_protocols.md`](file:///Users/soumil/Desktop/SciFair2026-27/analysis/benchmark_protocols.md):
  Preregistered experimental specifications for future physical QPU evaluations (not yet executed):
  - Phase-sensitive GHZ parity oscillation and multiple-quantum-coherence protocol for genuine entanglement witnessing.
  - Phase-sensitive QFT inverse-circuit interference protocol for certifying multi-qubit phase rotations.
  - Valid multinomial bootstrap uncertainty estimation replacing invalid binomial formulas.
  - Factorial 2x2 experimental matrix (Placement $\times$ Routing) to rigorously test placement causality.

---

## 2. Core Methodological Invariants

1. **No Spatial or Temporal Leakage:** Qubit rows logged within the same snapshot must never be used to predict contemporaneous neighbors. Time-series indexing must track the same physical hardware element across true temporal gaps.
2. **Persistence as the Primary Benchmark:** Superconducting qubit calibration drift is dominated by localized TLS fluctuations and periodic retuning jumps. Any statistical or ML model claiming utility must prove superiority over naive persistence (LOCF).
3. **Phase-Sensitivity Requirement:** Measurement outcomes evaluated solely in the computational basis cannot detect phase damping or phase-gate failures. No state fidelity or entanglement claims can be asserted from population counts alone.
4. **Placement vs. Routing Disentanglement:** Any claim of compiler routing performance must strictly hold initial physical placement constant or manipulate placement factorially.
