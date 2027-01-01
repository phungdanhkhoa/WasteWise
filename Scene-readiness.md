# TACO scene split: review packet (not a freeze)

**Disposition:** candidate prepared; human scene/mapping review is outstanding. This review reads saved CSVs only. No original or field image was screened here; no manifest, grouping or annotation was changed. Do not mark “verified” or start a locked training run from this packet.

## What the candidate contains

|OOF fold|Images|Provisional groups|Plastic|Glass|Metal|Paper|Cardboard|Ignore|
|---|---:|---:|---:|---:|---:|---:|---:|---:|
|0|458|32|686|83|181|68|83|385|
|1|470|31|650|86|184|67|80|494|
|2|461|32|703|85|170|69|82|454|
|Union before deduplication|1,389|95|2,039|254|535|204|245|1,333|

Five material columns count boxes, not images (3,277 in total); ignore is not a material class. All 1,389 candidate rows say `ai_preview_human_pending`. The proposed map in `mapping.csv` sums to these same class counts using `n_available` (includes eight food-waste boxes in ignore). Reconfirm mixed packaging, foam and lids before freezing. The 293 recorded edge rows (8 dHash + 243 time + 5 cross-batch time + 37 feature matches) give 284 distinct unordered pairs: zero severed among the **recorded** edges; no provisional group spans folds. Neither test establishes that all real-world scene identities were recovered. EXIF modification time and camera model are clues, not proof of a shared capture.

## Prioritize these pairs (numbers are 1-based data rows of scene-candidates.csv)

|Pair|IDs and exact paths|Group / fold|Observed concern and next decision|
|---|---|---|---|
|1|1173 `batch_7/000000.JPG`; 1305 `batch_8/000005.jpg`|scene_1173 / 1|Two byte hashes, one saved decoded-pixel digest. ID 1173: one plastic, zero ignore. ID 1305: one plastic, one ignore. This is a content duplicate with an annotation discrepancy. Same fold alone does not meet the lock.|
|31|199 `batch_10/000098.jpg`; 208 `batch_11/000007.jpg`|scene_197 / 0|Candidate shared tiled floor/stairs; 7 ratio matches, 5 inliers. Compare surrounding views for persistent background landmarks; leave uncertain if only tile repeats.|
|36|821 `batch_3/IMG_4875.JPG`; 1171 `batch_6/000002.JPG`|scene_817 / 0|Carton branding/white surface could be a repeated prop; 8 ratio matches, 5 inliers. Look for shared scene landmarks independent of the carton.|
|13|820 `batch_3/IMG_4874.JPG`; 1151 `batch_6/000025.JPG`|scene_817 / 0|Potential shared shipping label/tabletop; 26 ratio matches, 22 inliers. Check alongside 36 and its context. More matches do not certify identity.|

The candidate's duplicate pixel SHA-256 is `cad867fbfc60e81c105db2df11f4eaeab928d28507e2cfb8f9c66e5471a55071` (1,388 saved pixel hashes; 1,389 byte hashes). The checker uses the saved hashes without reopening images.

## Acceptance steps for the named reviewer

1. Inspect originals and neighboring frames at the flagged boundaries; check that other blocks, especially interleaved batch 6, do not bridge independent scenes or split a recaptured scene. Log `pair/group, decision (same/different/uncertain), reason independent of object branding, reviewer, date`. Keep uncertain pairs together conservatively or hold out pending review. Removing one edge need not split a transitive component.
2. For IDs 1173/1305, verify the same EXIF-oriented RGB pixels and compare original boxes/polygons, not merely the class counts. Resolve whether the plastic annotations describe the same object and whether the additional ignore region is valid. Choose one licensed, traceable canonical record and retain an alias/exclusion ledger with both original IDs, original hashes, annotation decisions, reviewer and date. Preserve both raw inputs. Do not simply sum the boxes or assume either ID is authoritative.
3. After sign-off, apply the adjudications to a **new version**, rebuild connected components and fold counts, recount all five labels/ignore from reconciled annotations, and check the class support in each held-out fold and the corresponding two-fold fit. Descendants inherit their source group/fold. Do not publish a post-dedup box total from this packet.
4. Re-run saved-edge/group checks and validate the proposed locked manifest. The existing `locked.validate_manifest` rejects a repeated byte **or** pixel digest anywhere, even within one fold; the candidate's separate aliases cannot both be admitted. Record approved source versions and digests before training. This packet is not approval for pilot or field data.

**Read-only checks from repo root:** `python3 -B scene_readiness.py` for recomputed counts, duplicate records and broken recorded links; `python3 -B -m unittest -v test_scene_readiness` for synthetic regression cases. The checker's zero exit means no recorded edge/group cut, **not** lock readiness. Existing reference: [Scenes.md](Scenes.md). Inputs: [candidate](taco-candidate.csv), [hashes](metadata/images.csv), [feature pairs](scene-candidates.csv), [mapping](mapping.csv), [lock validator](locked.py).

### 2027-01-01 — direct source check following the CSV review

Run `python taco_duplicate.py` with the local TACO originals. The 1,389 metadata records have 1,388 distinct saved pixel digests and zero exact pixel matches crossing provisional folds. Only the two flagged JPEGs were re-decoded for this check. Both file digests match their respective source records. EXIF-oriented RGB matches exactly at 6000 × 4000. Both are in fold 1.

|Image|COCO ID|Source category|Box xywh (px, rounded)|License field|
|---|---|---|---|---|
|1173|3636|Other plastic wrapper|3521,2398,161,268|null|
|1305|4049|Other plastic wrapper|3520,2402,161,265|CC|
|1305|4050|Unlabeled litter|5573,442,59,33|CC|

3636 and 4049 outline the same wrapper on visual inspection. Box IoU is 0.969408. Polygon IoU is approximately 0.953265 using an even-odd scan of 8 × 8 sample centers per pixel. This compares source labels only. Count the wrapper once after review. Inspect 4050 separately for ignore handling. The generic CC string alone does not establish license terms. Hold both aliases from release until source, canonical ID and geometry are signed off. No candidate rows changed.
