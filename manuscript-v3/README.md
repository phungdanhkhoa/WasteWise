# Waste recognition protocol v3

[Open the anonymized IEEE protocol](protocol.pdf). This draft describes a proposed five-arm study. Human agreement, final class support and official field results are pending. Figure 1 distinguishes paired-crop evaluation from full-scene evaluation. Table I specifies the denominators for the planned measurements.

The protocol uses [the current proposal](../Proposal.md), [experiment configuration](../protocol.json) and [verified related work](../Related-work-verification.md). See the [reviewer response map](Reviewer-map.md) and [citation checks](Citation-audit.md).

From this directory on macOS, with ReportLab, pypdf, the Arial fonts and the Tectonic IEEEtran bundle available:

```sh
python3 -B draw.py
tectonic --only-cached protocol.tex
python3 -B check.py
```

The checks read the compiled PDF and vector schematic and write [the page, font and SHA-256 record](pdf-check.json). The study requires independent field screening. An unapproved model-assisted draft generated suggestions for all 688 field candidates. Screener exposure and its effect on selection remain unresolved. A custodian-held label file and documented release after validation freeze are required for the proposed test procedure. No official training or test release is recorded here.
