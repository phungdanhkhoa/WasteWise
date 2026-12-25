# When do real detector crops help waste classification?
## WasteWise · Proposal v3 for supervisor review
A tight annotation can show an entire bottle while a detector cuts off its neck. A material classifier may rely on precisely that missing cue. We ask whether real detector crops improve classification beyond extra optimization on clean crops, and how much of any gain can be reproduced with two kinds of box perturbation.
Majchrowska et al. studied waste classification using annotated and detector-derived regions [1]. Ferreira et al. compared manual and detected crops for grapevine recognition [2]. Here we pair the training objects and hold the update budget fixed. The main comparison isolates the effect of replacing a clean view with a detected view on objects the detector can find.
## One baseline and four continuations
|Arm|Input on a material draw|Interpretation|
|A · Baseline|All eligible training objects, using annotated boxes (GT).|Starting checkpoint for B through E.|
|B · More GT|GT only on the matched training pool.|Control for further training on that pool.|
|C · Real|GT or the corresponding out-of-fold detection.|Exposure to real localization errors.|
|D · Empirical|GT or a sampled four-dimensional error from a similarly sized training object.|Preserves joint errors within size bands. Requires detector calibration.|
|E · Random|GT or independent fixed-range jitter.|No detector errors needed to generate jitter. The common eligibility pool still uses detections.|
## Scope of the claim
C minus B is primary. C minus D and C minus E estimate differences with uncertainty. A small observed difference cannot establish equivalence. B minus A combines further training with a change in eligibility. We will report it descriptively.
The five materials and field source follow the 25 December decisions. E, its range, the image-only architecture, seed budget and decision rule await sign-off. The pilot does not authorize a full run.
[1] Majchrowska et al. Waste Management (2022). doi.org/10.1016/j.wasman.2021.12.001
[2] Ferreira et al. Machine Learning and Knowledge Extraction (2026). doi.org/10.3390/make8040106
---
# Data, independence and crop construction
## Three sources with separate roles
|Role|Candidate pool|Before use|
|Train|1,389 TACO images with 3,277 boxes across five materials.|Verify scene groups and mapping, then freeze three group folds.|
|Validation|About 200 Wikimedia pilot images, including 30 calibration images.|Adjudicate hand labels. Separate all pilot groups from field.|
|Test|688 Wikimedia candidates in 402 provisional groups.|Screen manually, annotate, cross-check and lock with a signed-off manifest and SHA-256.|
The working TACO mapping contains 2,039 plastic, 254 glass, 535 metal, 204 paper and 245 cardboard boxes. The eight food-waste annotations move to ignore. Mixed packaging, foam and lids require review before recounting. Background is a rejection output. Ignore regions are excluded from material scoring and from sampled negatives. The detector label exporter omits ignored boxes, so they can still contribute to background loss. Resolve that policy before training.
## Guard against leakage
Keep each scene, object, source duplicate and its variants together across both models. Screen raw SHA-256, orientation-corrected pixel SHA-256 and 64-bit dHash. Inspect candidate pairs at Hamming distance at most six manually. Source overlap with pilot removes 89 of 861 field images plus 84 linked images. One remaining TACO pair needs inspection. Historical training membership is incomplete.
Two annotators independently label 30 pilot images. After agreeing on difficult cases, draw visible extents manually. Double-label 100 field images and report first-pass match rate, mean matched IoU and Cohen’s kappa including ignore. Adjudicate before locking. Aim for 25 independent groups per class before matching. No model may screen field candidates.
## Out-of-fold detection
Initialize three YOLO26m detectors independently from the same COCO yolo26m.pt. Train on two folds and predict the third. Fit a fourth on all TACO training images for validation and final testing. Propose 100 epochs, 640 px, batch 8, SGD at 0.01 with momentum 0.937 and cosine decay, seed 17. Record checkpoint hashes. Do not reuse the deployed waste weights.
Match in descending IoU order, one to one, ignoring class, at IoU ≥ 0.50 before padding. Add 10 px on each side to every crop, clip and resize to 224 × 224. Audit train versus validation match rates and IoU bins. Freeze detector settings on validation. The historical confidence 0.04 is a candidate only. Preserve low-score predictions separately for AP50.
---
# Paired training and evaluation
## Training controls
Use torchvision ConvNeXt-Tiny initialized with IMAGENET1K_V1, an image-only head for five materials and background, and no 637 handcrafted features. Train A for 1,500 updates. Restart B through E from the identical A checkpoint for 600 updates each, with a fresh AdamW optimizer, learning rate 0.0001, weight decay 0.01 and cosine decay to 0.000001. Use horizontal flips with probability 0.5.
Each batch has four reviewed background windows and 28 material draws. Shuffle class cycles and sample within each class in shuffled cycles. Keep object order, flips and negatives identical across B through E. For each material draw, one shared Bernoulli flag (p = 0.5) replaces the crop in C, D and E. No draw yields two examples. Exclude detector false positives from training.
## Perturbations proposed for approval
For D, store the center offsets divided by GT width and height and log ratios of detected to GT dimensions. Draw all four values jointly from another train group in the same size band. Use the square root of GT area after scaling the long image side to 640 px. Split at 32 and 96 px. Stop if a populated band has no independent donor. For E, draw each component independently from uniform [−0.10, 0.10]. Fix these values before training. Apply errors before padding.
## Reporting and decisions
Use seeds 17, 42, 73, 101 and 137, subject to budget approval. Estimate seed-mean differences with 10,000 paired group bootstrap draws and 95% intervals. Flag resamples missing a class. Report per-seed variation separately. The proposed success rule requires C minus B ≥ 2 percentage points in detector-crop macro-F1, lower interval bound above zero, and GT accuracy loss at most one point versus B.
Evaluate A on paired GT and detector crops of the same objects. Report accuracy, per-class F1, confusion matrices and counts in [0.50, 0.70), [0.70, 0.85) and [0.85, 1]. Include missed objects in per-material system AP50. Report rejection of verified false positives separately. Retain image, group, split, source, GT and detected boxes, IoU, confidence, label, arm, seed, prediction and probabilities for every evaluated crop.
All official training awaits design approval. Release test predictions only after annotation lock and validation freeze. Report new estimates only.
