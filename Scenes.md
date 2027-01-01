# TACO scene review · 25 December 2026

**Candidate for human review.** The automated search is limited to TACO. A visual AI pass examined the 15 numbered thumbnail grids and 37 candidate pairs. No human scene approval is claimed. The previous eight-component assignment pooled up to 447 images in one group and placed a possible shared indoor setting on opposite sides of a fold. This version keeps those views together.

## From raw images to groups

1. Check all 1,389 TACO file hashes against metadata/images.csv. The stored metadata has 1,389 distinct byte hashes and 1,388 distinct decoded-pixel hashes. Keep repeated pixels in one group. Retain raw IDs and box counts for review.
2. Review consecutive runs using scene_grid.py. The zero-based index in taco-candidate.csv corresponds to the displayed position in that batch sorted by filename. The starts recorded in scene_groups.py are visual judgments of changes in setting, lighting or capture sequence. Blocks can span more than one physical scene. Long ambiguous runs are deliberately grouped, including batch 6 with interleaved tabletop, street and pond views.
3. Check model and EXIF modification time when available (416 images). Link consecutive photos from the same camera model less than ten minutes apart, including 5 cross-batch links among 243 links. A camera model is not a unique device. Modification time need not equal capture time.
4. Include all 8 dHash candidates at distance ≤6. Search adjacent filenames, similar HSV histograms and neighbors of RootSIFT descriptors. Of 21,247 candidate pairs, 37 had at least five inliers in a partial affine fit or 14 ratio-test matches. Review those pairs using scene_preview.py. This retrieval is not exhaustive. Sand, paving, logos and repeated product textures can produce false matches. Keep ambiguous links together pending human review.
5. Join overlapping blocks and links transitively. Balance the components across three held-out folds. Report retained box counts in fold-counts.csv. Each training run uses the other two folds. The later full detector uses the union. Validation and test counts require approved annotations.

## Cross-batch pairs found by local features

|Pair in preview|Files|Reason to keep together|
|---|---|---|
|1|7/000000.JPG and 8/000005.jpg|Matching palm base, bottle and shadow. Also flagged by dHash.|
|13|3/IMG_4874.JPG and 6/000025.JPG|Similar shipping label, box, tape and white tabletop.|
|31|10/000098.jpg and 11/000007.jpg|Possible shared tiled floor near stairs. Only five inliers. Previously separated.|
|36|3/IMG_4875.JPG and 6/000002.JPG|Matching carton branding against a white surface. Weak geometry, possible repeated prop.|

These cross-batch judgments are conservative and may overmerge. Prioritize 31 and 36 during human review. Keep every image derivative in its parent fold. Rebuild after any change to the boundaries or material mapping.

## Counts and checks

|OOF fold|Images|Groups|Plastic|Glass|Metal|Paper|Cardboard|Ignore|
|---|---|---|---|---|---|---|---|---|
|0|458|32|686|83|181|68|83|385|
|1|470|31|650|86|184|67|80|494|
|2|461|32|703|85|170|69|82|454|
|Train union|1,389|95|2,039|254|535|204|245|1,333|

The five material columns contain boxes. Positive groups for plastic, glass, metal, paper and cardboard respectively number 32/13/23/22/18 in fold 0, 30/16/28/21/23 in fold 1 and 32/15/26/21/25 in fold 2. These are training counts. The field target of 25 groups per class is a separate screening requirement.

Run python folds.py and python -m unittest -q from the repository root. The regression tests cover retained IDs, counts, exact duplicates, recorded links, group isolation, and the revised rehearsal. Full retrieval needs the original TACO files and OpenCV. The preview images stay local.

### Cross-batch review, 1 January 2027

Run `python scene_background.py` from the repo root with OpenCV and the original TACO files. [Pair-level results](scene-background.csv) reproduce the full-frame inlier count for all 37 previously flagged pairs. Refit the same matcher using only descriptor centers outside **all** original COCO boxes, expanding each side by a fraction of image width or height. Retain the original retrieval criterion of at least 5 inliers or 14 ratio matches. Fewer than 4 descriptors on either side means insufficient evidence for the implementation and is recorded as missing, never as a negative decision.

|Margin|Flagged again|Below threshold|Insufficient|
|---|---:|---:|---:|
|0%|28|7|2|
|2.5%|26|9|2|
|5%|26|8|3|

Pair 31 retains 5 inliers at all three margins. Repeated tile patterns could explain these correspondences. Pair 13 retains zero centers on the left even at zero margin. Pair 36 retains only three on the left. Keep all three links pending independent review. This sensitivity check cannot detect unexamined pairs. Descriptor patches can extend inside boxes even when their centers are outside. The retrieval counts do not estimate how many true scenes overlap. No assignments were changed.
