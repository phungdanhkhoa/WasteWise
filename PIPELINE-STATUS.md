# WasteWise v3 pipeline status — 25 December 2026

**Status: prepared for supervisor review, not approved for official training or field testing.** This is a code-and-provenance review of commit `ec79fd07cb62164df63fdf36964c3db2cf124e2f`, not research results.

## What is verified

| Check | Evidence |
|---|---|
| Fixture-based regression suite | `python -B -m unittest -q`: **43/43 passed** on the Mac on 25 December (0.770 seconds). No new model fits. |
| Five-arm implementation | [crops.py](crops.py), [classify.py](classify.py): A uses all eligible training GT; B–E start from the same A checkpoint and share the matched object pool and draw schedule. C uses real OOF detector crops; D uses joint empirical perturbations from a different train group; E uses independent fixed-range jitter. |
| Stage guards and evaluation | [study.py](study.py), [locked.py](locked.py), [analyze.py](analyze.py), [metrics.py](metrics.py): approval/input hashes, assignments, shared-prediction checks and paired group bootstrap are implemented. The supplied [approval template](run-template.json) remains disabled. |
| Recorded detector-only rehearsal | [trial-grouped.json](trial-grouped.json) and [README](README.md): 72 distinct TACO development images with 56/213 annotated objects matched (26.29%) after three one-epoch detector fits. The 0.8387 mean IoU is conditional on those 56 matched objects. This earlier run was inspected, not repeated in this review. |

The rehearsal does **not** establish classifier accuracy, generalization to field images, an advantage of C against B/D/E, or full five-arm execution. No official performance or inter-annotator agreement estimate exists.

## Open requirements before official training/testing

1. Obtain supervisor sign-off on the five-arm design, mapping, jitter bounds, image-only architecture, seed budget, decision rule and ignore handling. Keep the approval template false until the approval is recorded.
2. Complete and adjudicate the independently labeled 30-image calibration set and the 100-image cross-review. Complete field screening and group/provenance review; reconcile support across all five classes. Do not use model predictions to select the held-out field images.
3. **Detector ignore policy:** [detector.py](detector.py) currently omits `ignore` boxes from YOLO labels. Their regions may still contribute to detector background loss. Specify and test the intended training policy before official fit; do not claim masked loss. Classification background windows must remain reviewed and disjoint from ignored and target regions.
4. **Test blindness:** the stage runner gates field prediction behind a validation-release approval, but [locked.py](locked.py) currently verifies and parses the full test annotation manifest at entry, even for non-test stages. This is not code-enforced label blindness. Separate a pre-release split/hash attestation from the custodian's withheld test labels, bind them on release, and regression-test this access boundary if strict blindness is required.
5. **Validation calibration:** `protocol.json` fixes the proposed operational confidence at 0.04; `run-template.json` also requires a lower AP-stream cutoff. Record the calibration procedure, raw validation evidence and signed frozen thresholds. A pre-registered threshold is not evidence that it was validated. Keep field predictions out of calibration.
6. Rehearse the full five-arm runner end-to-end on synthetic or explicitly development-only data without weakening official gates: exercise checkpoint creation and sameness, the shared schedule, all-arm predictions, FP review, metrics and output tables. Only then proceed with the approved study. Do not label fixture outputs or detector smoke timing as official findings.

## Reproduction and safety

From this repository, use a compatible local Python environment with NumPy, Pillow and ReportLab for the fixture tests:

```sh
python -B -m unittest -q
```

The official stage order is documented in [README](README.md): `verify → detectors → quality → fit (each approved seed) → validation → authorized test release and independent FP review → test metrics`. Official runs require their own immutable input/approval records and a fresh output directory. This review contains no field images, raw labels, private review correspondence, or unapproved results.
