# Field review order · coordinator only (metadata triage, not labels)

**Scope:** The candidate screening queue has not been approved or frozen. All 688 candidates (402 provisional groups) remain unreviewed; `screening.csv` still has blank decisions/reviewer fields. This packet does not inspect pixels, assign material classes, exclude any new record, merge any group or change the test manifest. The 173 previously isolated records (89 source overlaps and 84 linked-group records) remain outside the queue.

Use [field-review-order.csv](field-review-order.csv) with the existing local `Review.html`. This is a **private screening coordinator** worklist, not a blind-annotation assignment: original IDs contain collection labels. Do not send it, reference panels or source identifiers to blind annotators; use the existing opaque-ID packaging after screening approval.

## Review in this order

|Priority|Directly flagged records / reason|Complete provisional groups to review|Images in those groups|
|---|---|---:|---:|
|P0|3 linked to calibration by author; 1 TACO neighbor; 2 cross-group dHash endpoints|4|41|
|P1|7 other within-group dHash endpoints (5 pairs)|3|25|
|P2|Remaining pilot-author links not covered by P0/P1|19|64|
|P3|No flag in these saved metadata searches|376|558|
|Total|93 distinct directly flagged IDs; 595 without a direct flag|402|688|

The seven reference-bearing groups span 66 images, including 13 directly referenced field IDs. The author audit has 295 candidate author-name matches, 84 field IDs across 21 groups (48 pilot IDs); do not treat same author as confirmed same scene. Taking the union of author and reference flags yields 93 directly flagged field IDs in 26 groups (130 images reviewing whole groups), not 84+13 independent images. A metadata flag only triggers examination; absence of a flag is not proof of eligibility.

### First three decisions (P0)

1. **Calibration conflict:** `ww_84799985` matches the saved normalized author keys of `wc_car_119124420`, `wc_car_135537544`, `wc_car_138400915` in `grp_e93804321b58c36f`. Review as a packet and obtain the supervisor's rule on using authors as group keys. Existing alternatives: if enforcing author separation from the 30 calibration images only, set this group aside (685 images/401 groups remain before manual filtering); if enforcing it against all 400 pilot images, set aside 21 author-linked groups (604 images/381 groups remain before filtering). No alternative has been applied.
2. **Training reference:** `wc_org_36544443` vs `batch_5/000100.JPG` (TACO; dHash distance 6, no identical SHA). Review with its existing `grp_0d32422fbb62cf08` (17 images). Verify the identity from the actual images; do not infer content or material from file names.
3. **Possible cross-group leakage:** `wc_pap_33060197` vs `wc_pap_45046898` (dHash 5; groups `grp_fb1d397000dbbef3` and `grp_d1effad6df401268` totaling 21 images). Keep as one *review packet*, not a changed group. Human adjudication decides same/different/uncertain and whether duplicates need canonicalization. Other dHash pairs are already within groups; check all using [field-neighbors.csv](field-neighbors.csv).

## Divide the remaining work for three people

One coordinator leads the 130-image priority review, with the supervisor resolving uncertain identity/source policy. Nothing is automatically rejected. Once common screening rules are agreed, reviewers A/B/C may process the 558 unflagged images in parallel using the P3 batches of the CSV, with **186 images each**. Every existing group is assigned in full to one batch. Keep the reference review separate from later blind annotation; the assignments here are logistics for screening alone.

For each field image still under consideration, record a human decision/reason/actual reviewer in the original offline review workflow. Screen all actual images for relevance, usable annotations, privacy/licensing and scene identity using the agreed criteria; don't inherit a whole group's label or pass decision from one member. Where a flag cannot be resolved, record it as unresolved and escalate before freeze. Recalculate eligible image/group counts and per-material coverage only from reviewed outcomes, not the class-like strings in IDs. Preserve the initial exclusions and any later decision audit trail.

The order is reproducible from saved `screening.csv`, `source-review.csv`, `field-neighbors.csv`, and the TACO hit in `pairs.csv`: group closure of the calibration, TACO and cross-group reference flags; then other dHash groups; then remaining author-linked groups; finally other groups. P3 group sizes sorted descending (ties by group ID), assign next whole group to currently least-loaded A/B/C (ties by batch); members sorted by ID. Recheck if the source queue or accepted grouping changes. No claim of reduced image count: grouping and prioritization avoid disjoint review, but all 688 still require human screening unless exclusions are genuinely approved.

Evidence: [Field-audit.md](Field-audit.md), [source-review.csv](source-review.csv), [field-neighbors.csv](field-neighbors.csv), [audit.csv](audit.csv), [Blind-annotation.md](Blind-annotation.md).
