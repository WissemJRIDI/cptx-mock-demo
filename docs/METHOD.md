# Method

```mermaid
flowchart LR
    A[Space-filling design] --> B[Measure batch]
    B --> C[PCA + GP surrogate]
    C --> D[EI scoring]
    D --> E[Next batch]
    E --> B
```

- **PCA** compresses correlated multi-channel readouts before modelling.
- **GP surrogate** (RBF kernel, exact inference, fixed hyperparameters)
  models response and uncertainty over the factor space.
- **Expected Improvement** scores unmeasured wells, balancing exploration
  against exploitation; batches enforce minimum separation.
- **Closed loop**: measure, refit, repeat — no human picks wells.

Teaching-scale simplifications are listed under Limitations in the README.
