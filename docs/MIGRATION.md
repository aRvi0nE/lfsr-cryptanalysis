# Migrating the existing repository

The delivered archive contains only source files and documentation. It does not include or modify your original Git history, local PDF, generated binaries, experimental CSVs, existing figures or virtual environment.

## Apply the patch and preserve existing outputs

Review your existing working-tree changes and back up any important untracked files.
Save the supplied Git patch outside the project. Run the following from the repository root,
adjusting the patch path to where you saved it:

```bash
git status --short
git apply --check /path/to/lfsr-reorganization.patch && git apply /path/to/lfsr-reorganization.patch
```

If the check fails, stop and inspect the conflict rather than forcing the patch. The patch
relocates the source files automatically; no manual copying or deleting is necessary.
It does not stage or commit the changes.

The original and generated test data files are intentionally outside the patch. Move them
to the new data directory (without overwriting an existing file):

```bash
mkdir -p data
for file in original.pdf encrypted.bin decrypted.pdf; do
    if [ -f "$file" ]; then
        mv -n -- "$file" data/
    fi
done
```

Existing CSV and figure paths remain exactly the same. Their contents are not modified
by the patch, and they do not need to be regenerated.

## Old paths and new paths

| Original file | New location |
| --- | --- |
| `cipher.py` | `src/lfsr_breaker/cipher.py` |
| `gaussian_attack.py` | `src/lfsr_breaker/attacks/gaussian_attack.py` |
| `gf2.py` | `src/lfsr_breaker/gf2.py` |
| `nullspace_attack.py` | `src/lfsr_breaker/attacks/nullspace_attack.py` |
| `complexity_study.py` | `experiments/complexity_study.py` |
| `threshold_study.py` | `experiments/threshold_study.py` |
| `parallel_threshold_study.py` | `experiments/parallel_threshold_study.py` |
| `report_plots.py` | `reporting/report_plots.py` |
| `PROGRESS.md` | `docs/PROGRESS.md` |

The two Gaussian elimination functions previously implemented in the Gaussian attack module are now defined in the GF(2) module. This is a relocation, not a replacement of the algorithms.

The patch already removes the obsolete source paths from the repository root. Review the deletions and additions with `git status --short` before committing.

## Verify locally

Activate the existing virtual environment, or recreate it if it was moved between directories. The project uses an editable package installation.

```bash
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m lfsr_breaker.gf2
python -m lfsr_breaker.cipher
```

The cipher command regenerates the demo binary and decrypted file in `data/`. These should match the previous outputs when using the same PDF and the unchanged demo configuration. It includes a comparison against the reference cipher and an exact round-trip check.

To verify report plotting without overwriting existing figures, first back up the figures and run:

```bash
python -m reporting.report_plots
```

The existing parallel CSV does not need to be regenerated. Do not rerun the overnight experiment merely to validate the folder reorganization.

## Output compatibility

- Input and demonstration output filenames are unchanged; their directory changes to `data/`.
- Results and figures preserve their original paths, filenames, schemas and figure definitions.
- Experiment configuration and random-number generation are unchanged.
- Running a study overwrites its corresponding CSV. Results of the parallel study are written in completion order; ordering and measured wall times may differ on reruns.
- Exact PNG/SVG bytes can differ between library versions or metadata generation runs.
- The revised ignore rules allow the CSVs and figures to be committed. Check that the input/decrypted PDFs and encrypted binary are not already tracked; ignoring a previously tracked file does not untrack it.

No experiment was rerun during the reorganization; the runtime verification above remains a local task.
