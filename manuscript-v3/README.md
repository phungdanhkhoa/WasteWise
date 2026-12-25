# Waste recognition protocol v3 (25 December 2026)
Separate migration of the 22 December IEEE protocol, aligned to WasteWise-v3 Proposal.md and protocol.json at ec79fd07cb62164df63fdf36964c3db2cf124e2f. Protocol only; pending supervisor approval, no official training or field predictions performed, no submission.

Source: protocol.tex, sources.tex, draw.py, Reviewer-map.md. Build from this directory: Python -B draw.py (ReportLab + Arial), tectonic --only-cached protocol.tex, Python -B check.py (pypdf). See pdf-check.json and Citation-audit.md plus its v3 entry. Original manuscript directory remains unchanged.

Pending implementation checks: the current runner parses all locked split annotations, including test GT, before release. Test prediction release is distinct from GT access; resolve a custodian/integrity-only policy before claiming no test-label access. Record matched-group support by class and zero-match groups, and do not use conditional bootstrap intervals as confirmatory results.
