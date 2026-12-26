# WasteWise · 25 December 2026

Proposal v3 is for supervisor review. Official training and test release remain disabled. A separate unapproved AI draft generated suggestions for all 688 candidates. Reviewer exposure is unknown. Record exposure and obtain a supervisor decision on eligibility before locking the test set. Keep hints outside independent screening and annotation. Do not interpret retrieval terms as labels.

## Checks and provenance

Run python -m unittest -q with NumPy, Pillow and ReportLab. The ML environment is pinned in requirements-runner.txt. Tests use fixtures. The only model fits exercised on real images are the TACO-only rehearsals. The official five-arm workflow still requires an approved protocol and an end-to-end rehearsal.

The source checkout is ~/Final-Year-Project-PDK at 9fd864159c7498bcad6ecf8bafdcb433a78fbe53. Its scripts/sweep_detector_conf_gate_yolo26m.py lines 23 and 130 identify external_datasets/taco_field_clean_v1/test. scripts/build_taco_field_clean.py lines 66–78 select the first 120 eligible novel TACO IDs. runs/audits/yolo26m_conf_gate_alpha_sweep.json reports 120 images and 461 GT boxes. This differs from the 861 Wikimedia candidates. The original 120-ID list is unavailable. Use validation to freeze the new threshold.

Run audit.py from this directory with ../WasteWise-pilot/pilot400 and the original checkout available. audit.csv reports overlapping counts at inclusive dHash thresholds. For pilot, byte SHA includes either source or stored file and pixel hashes refer to the stored image. pairs.csv contains flagged pairs. Of the 861 rows, 89 match pilot sources and 84 are linked by group. excluded.csv records the 173 exclusions. One further dHash-6 pair needs human inspection. arm_a_train and arm_a_val are development archives. The old Windows training inventory is missing.

Run review.py to generate Review.html locally and open it in a browser. The first item compares wc_org_36544443 with batch_5/000100.JPG. Decisions are local to that browser profile. Export CSV after each session. screening.csv is the blank queue. Count unique retained groups per visible class and flag fewer than 25. No annotations or eligibility decisions are implied by these files.

Run folds.py to regenerate the proposed folds from the reviewed blocks and saved links. The script balances group, image and class counts with 1,200 seeded assignments. Never use taco-candidate.csv as the locked split. mapping.csv retains the pre-review hard cases and moves Food waste to ignore.

## TACO rehearsal only

**Current rehearsal with revised groups.** Run bash trial.sh --grouped from a fresh checkout. The saved run in trial-grouped.json is the reference for timing and pipeline checks. The classifier was never trained. See [scene audit](Scenes.md) and [literature review](Related-work.md).

|Held-out fold|Matched / GT|IoU [0.50,0.70) / [0.70,0.85) / [0.85,1]|Epoch s|Wall s|
|---|---|---|---|---|
|0|17 / 108|2 / 6 / 9|21.85|25.88|
|1|20 / 53|4 / 4 / 12|21.17|24.43|
|2|19 / 52|3 / 2 / 14|21.44|24.33|

56 / 213 = 26.29%. Among the 56 matched objects only, the mean IoU is 0.8387 and median is 0.8779. Nine matches fall in the lowest IoU band. Each detector trained on 48 TACO images and predicted 24 held-out images. There are 72 distinct IDs, no group crossing folds, and no field or pilot images. The sample changed from the earlier rehearsal, so do not interpret the difference as an effect of splitting.

### Superseded rehearsal and shared settings

One group under the revised policy (scene_373) crossed folds 0 and 2 in the original rehearsal. This is a grouping conflict, not proof of an identical object. Preserve the first run for traceability only.


Run bash trial.sh with the original TACO images and annotations, the generic COCO checkpoint and the paths in trial.py. CPU Apple M1, YOLO26m, SGD 0.001, batch 4, one epoch, 320 px, seed 17. Three disjoint sets of 24 drawn from earlier development folds. Each model saw 48 training images and evaluated the remaining 24. Native prediction at confidence 0.04. Greedy class-agnostic matching before padding at IoU ≥ 0.50. Training epoch log time includes validation. Wall time is the entire train call. This small pilot cannot forecast full-scale GPU runtime or paper performance.

|Fold|Matched / GT|IoU [0.50,0.70) / [0.70,0.85) / [0.85,1]|Epoch s|Wall s|
|---|---|---|---|---|
|0|13 / 51|0 / 3 / 10|23.60|45.64|
|1|15 / 39|0 / 3 / 12|22.60|25.73|
|2|18 / 73|1 / 5 / 12|25.49|28.81|

46 / 163 = 28.22%. Mean IoU 0.8818, median 0.8874 among matches only. The small number of low-IoU matches limits analysis. trial.json records IDs, IoUs, checkpoint SHA and times. No pilot checkpoint is eligible for reuse.

## After approval only

Keep run-template.json disabled. Validate group integrity and input digests with study.py verify ROOT RUN. The stages detectors, quality, fit --seed N and validation use TACO and validation imagery only. Complete independent FP reviews and resolve any train versus validation shift. A uses all eligible training GT. B through E use the common matched subset. E needs no measured residuals, although selecting the paired subset needs the detector. After validation freeze and a separate test-release.json, the first test invocation creates proposals and the review template. Complete test-review.jsonl before the second invocation. Preserve the frozen predictions and first-pass labels.

In mapping.csv, n counts the full source annotation catalogue. n_available counts only the 1,389 local images, yielding 3,277 target and 1,333 ignored boxes. Use n_available to reconcile the fold table.

## Additional TACO scene checks

[Scenes.md](Scenes.md) documents source checks, human review limits and the replacement of the eight-component batch split. [Related-work.md](Related-work.md) covers the eight items on page 05 and an introduction draft.

[Field and pilot source audit](Field-audit.md) covers the 688-image queue, within-field pairs, possible author overlap and the limits of the historical audit. No new exclusions have been applied.

[First-pass agreement](Agreement.md) describes blind assignment and COCO comparison for the 30-image pilot and 100-image cross-review. No observed agreement scores are available.


### Withhold test labels

The custodian prepares the complete test.jsonl privately, retaining its SHA-256 for approval. Run the following inside the private directory with this repository on PYTHONPATH to create the public-to-runner index.

```python
from pathlib import Path
from analyze import load
from locked import sha, test_index_row, write_rows
labels = Path("test.jsonl")
index = Path("test-index.jsonl")
write_rows(index, map(test_index_row, load(labels)))
print(sha(labels), sha(index))
```

Enter both digests in approval.json. Transfer only test-index.jsonl to ROOT during development. Use opaque file names and IDs. The custodian confirms support for all five classes before signing off. After approval of test-release.json against the frozen validation metrics and approval digests, place the unchanged test.jsonl in ROOT. The test stage checks digest, row order, metadata and labels before inference. Use a new run directory for this revised input schema. The runner cannot enforce file permissions outside its own process.
