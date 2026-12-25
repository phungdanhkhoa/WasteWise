# WasteWise · 25 December 2026

Proposal v3 is for supervisor review. Official training and test release remain disabled. No field images were passed to a model. All field comparisons here use saved fingerprints and source IDs. Do not interpret retrieval terms as labels.

## Checks and provenance

Run python -m unittest -q with NumPy, Pillow and ReportLab. The ML environment is pinned in requirements-runner.txt. Tests use fixtures. Only trial.sh has been exercised on real training images. The official five-arm workflow still requires an approved protocol and an end-to-end rehearsal.

The source checkout is ~/Final-Year-Project-PDK at 9fd864159c7498bcad6ecf8bafdcb433a78fbe53. Its scripts/sweep_detector_conf_gate_yolo26m.py lines 23 and 130 identify external_datasets/taco_field_clean_v1/test. scripts/build_taco_field_clean.py lines 66–78 select the first 120 eligible novel TACO IDs. runs/audits/yolo26m_conf_gate_alpha_sweep.json reports 120 images and 461 GT boxes. This differs from the 861 Wikimedia candidates. The original 120-ID list is unavailable. Use validation to freeze the new threshold.

Run audit.py from this directory with ../WasteWise-pilot/pilot400 and the original checkout available. audit.csv reports overlapping counts at inclusive dHash thresholds. For pilot, byte SHA includes either source or stored file and pixel hashes refer to the stored image. pairs.csv contains flagged pairs. Of the 861 rows, 89 match pilot sources and 84 are linked by group. excluded.csv records the 173 exclusions. One further dHash-6 pair needs human inspection. arm_a_train and arm_a_val are development archives. The old Windows training inventory is missing.

Run review.py to generate Review.html locally and open it in a browser. The first item compares wc_org_36544443 with batch_5/000100.JPG. Decisions are local to that browser profile. Export CSV after each session. screening.csv is the blank queue. Count unique retained groups per visible class and flag fewer than 25. No annotations or eligibility decisions are implied by these files.

Run folds.py with metadata/images.csv and trial.json. The provisional split keeps entire batches and their dHash connections together. It minimizes deviations from thirds for image and per-class box counts. After merging temporally adjacent batches, these eight conservative groups are not verified scenes. Never use taco-candidate.csv as the locked split. mapping.csv retains the pre-review hard cases and moves Food waste to ignore.

## TACO rehearsal only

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

scene.py reads TACO only. Of 1,389 photos, 416 have EXIF model and date fields. Five cross-batch adjacencies share a camera model within ten minutes (8 to 425 s). This is a conservative screening heuristic. Camera model and EXIF modification time cannot establish capture identity. The five pairs show different objects on preview. To limit leakage, folds.py keeps their batches together pending review. All eight dHash pairs and all five time-based pairs now stay within folds. None of the ten endpoints of the temporal pairs occurred in the 72-image rehearsal.

The new fold 1 is one large batch component. It needs a finer scene review before approval. The small rehearsal used the earlier development folds archived in metadata/images.csv. The proposed full training folds are only in taco-candidate.csv. No validation or field example enters either TACO split.
