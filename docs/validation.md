# Validation evidence and next checks

This page is for contributors changing the detector and reviewers assessing what its tests
establish. Maintainers should update it when tests, validation data or performance claims
change. It records implementation checks separately from accuracy evidence, so users can
judge the limits of a proposed four-mark group. It is not a release history.

## Automated checks

The PR's previous baseline (`ad64612`) has 150 synthetic/API tests. The recorded GitHub run
[45227039748](https://github.com/bolton-brush/corner-fiducials/actions/runs/45227039748)
passed on Python 3.9, 3.11, 3.12 and 3.13, built wheel/source distributions and passed Twine
checks. These results apply to that commit. Contributors must record checks for later
changes separately; a configured workflow alone is not a passed test.

Tests cover the ten source entries (eight unique coordinate tables), arbitrary rotations
and reflections, bright/dark synthetic spots, uint8/uint16/float arrays, unchanged caller
pixels, invalid inputs, ambiguous names, shared patterns, multiple groups, conflicting
combinations, search limits and review priorities. Optical circle/cross coverage is a
synthetic smoke check, not a real-image center-localization study.

The guided-search regression now omits each of A/B/C/D from the initial candidate list
while keeping all four marks in the image. It records recovery for A/D and failure for B/C
in the Bolton-Brush fixture. A separate test removes pixel evidence and checks that the
predicted center is not inserted as a detection. These tests disclose the PoC limitation;
they do not implement general missing-corner recovery.

For the earlier 132-test implementation, the recorded local checks included the locked
Nix environment (Python 3.14), distribution construction, Twine checks and an installed-wheel
import/template/detection smoke check. Do not automatically attribute that Nix result to
the current revision. See [development.md](development.md) for commands to rerun checks.

## Real-image development observations

Early smoke checks used three previously reviewed images. Two produced a group near the
saved point locations; one showed a substantial discrepancy. Local searching was added
because whole-image extraction missed faint points among strong anatomy/text responses.
A later manual review revisited an annotation disagreement; this was development-data
adjudication, not an independent accuracy result.

A subsequent pilot inspected eight images. Seven supplied complete unordered groups
(nine groups total); one was partial and excluded from complete-group correctness counts.
Five were historical development revisits; three had no annotations in the checked local
history, but were not established as unseen independent subjects. All eight are now
considered development data. Records indicated no point edits after predictions were
revealed, but physical A/B/C/D identities were not independently verified.

The bounded output contained matches near every complete pilot reference group, along
with duplicate localizations and unsupported/mixed groups. Review priorities were added
in response to those extra proposals. This does not establish improved raw detection,
coordinate accuracy, physical names, template identity or generalization. Per-image data,
annotations and local source inventories are not distributed with the package.

A later diagnostic recovered omitted template explanations by fitting isolated four-point
groups or using four neighbors instead of two. This exposed incomplete interpretation
of discovered points, tracked in issue #2; it did not implement or validate a fix.

## What remains to be measured

No independent subject-separated real-image evaluation establishes detection accuracy,
letter identity, optical center accuracy, multiple-group correctness, Michigan outermost
selection or calibrated scores across all patterns. Unsupported later Forsyth patterns
and Richardson are outside the fixed-table catalogue.

For the next evaluation, contributors should:

1. Reserve independent subjects that were not used to tune extraction, matching or review
   cutoffs. Record cohort selection and dependency/configuration versions.
2. Label actual visible points, true groups, template geometry, A/B/C/D identity where
   knowable, and partial/unjudgeable cases before examining predictions. Record annotation
   disagreements and adjudication separately.
3. State point-error units and tolerance; report complete-group correctness, missed groups,
   false extra groups, wrong labels, unresolved template/name cases, truncation and review
   workload. Keep collection origin separate from compatible pattern geometry.
4. Store image data and per-image records outside the repository. Publish only material
   authorized for distribution, and update this page with aggregate evidence and its limits.

Do not count every returned hypothesis as a true punching or interpret a heuristic score
as probability of correctness. Accuracy of a different implementation is not evidence for
this library.

## Checks for the December 1, 2026 review revision

All **155 tests passed locally on CPython 3.9**, including the four missing-candidate
cases and the example's folder preparation, save-before-reveal, revision history, source
immutability, restart and changed-input checks. Wheel and source distributions built with
`python -m build --no-isolation`; Twine metadata checks passed for both. The source archive
includes the review HTML and instructions. A browser check with a synthetic image exercised
four-point annotation, saving and detector overlays in the English interface. No real-image
accuracy evaluation or new Nix run was performed for this revision. Remote results, once
run for the pushed commit, remain available in GitHub Actions.
