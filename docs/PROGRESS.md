# Development checkpoint

## Objective

Understand the weaknesses of single-LFSR stream ciphers through mathematical derivation, implementation and controlled computational experiments.

## Completed by the original project

- Reference LFSR, optimized Numba-backed XOR and round-trip verification.
- Extraction of 40 inferred keystream bits from the predictable PDF signature.
- Gaussian reconstruction and finite-prefix validation.
- NumPy-based batched GF(2) solver and linear-complexity study (145,332 configurations).
- Reduced row echelon form, particular solution and nullspace basis.
- Candidate evaluation using structural PDF keywords.
- Pilot threshold study and parallel length/threshold experiment (1,800 configurations, 48,600 threshold rows).
- Report plotting script generating five PNG/SVG figure pairs.

## Main findings

- LFSR sequences can be reconstructed from sufficient consecutive keystream bits; the relevant parameter is effective linear complexity, not simply the nominal register length.
- For the sampled random configuration model, about half of large registers exhibit a reduced complexity, with a mean deficit approaching one register.
- The recorded parallel study found a sharp reduction in successful recovery at higher nominal lengths under the fixed candidate budget.
- Raising the observed keyword threshold from one to two removed the 55 observed false acceptances in this experiment. This is specific to the tested PDF and conditions.

## Repository organization checkpoint

The source archive has been reorganized into reusable code (`src/lfsr_breaker/`), experiment drivers (`experiments/`), plots (`reporting/`) and documentation (`docs/`). The GF(2) solvers now share one module. The experiment settings, algorithms, CSV schemas, result names and plot definitions are retained. The local input and demo output files now belong in `data/`.

Static comparison of the source is used for this reorganization; the reorganized experiment scripts have not been executed. The source archive did not include existing CSVs, figures or the test PDF.

## Remaining

- [ ] Transfer existing local files into the reorganized layout.
- [ ] Install the editable package in the local virtual environment and verify the demonstration and plotting commands.
- [ ] Finish the scientific report, including experimental assumptions and limitations.
- [ ] Review, commit and push the final repository.

## Scope

Development is complete for the intended educational investigation. Further cipher families, additional plaintext hypotheses and different solvers are deferred rather than prerequisites for the final report.
