# Interpreting uncertain detections

The library proposes groups of four reference marks in a grayscale radiograph. It does
not accept a group automatically. A person using the result must inspect the image, the
alternative explanations and warnings. This page explains the main failure cases;
[api.md](api.md) defines the fields, and [algorithm.md](algorithm.md) explains the search.

## Pattern identity and letter assignments

Original Forsyth Twin, Fels and ordinary Oregon share exactly the same coordinate table.
They are one geometric pattern with three collection aliases, fitted once. A returned
`template_types` tuple lists compatible selected aliases; it cannot tell which study an
image belongs to. Distinct patterns can also fit nearly equally well when their shapes
are similar relative to pixel localization error. See [the source table](templates.md).

A/B/C/D are the reference document's mark labels. They are not fixed screen corners.
Near symmetry of the four-point shape can allow different letter assignments with similar
fit errors. `label_status='ambiguous'` and `named_points=None` require the caller to retain
the tentative mappings in `best` and `alternatives`. `unresolved_due_to_limits` also leaves
`named_points=None`. Even `distinguishable` means distinguishable among explanations found
by this search, not independently verified physical identity.

## Multiple groups and false combinations

One film can contain several punchings. The detector may return a real four-mark group,
another real group, and a false group made from some points in each. `conflicts_with`
identifies returned groups sharing candidate indices. It does not determine which group
is real. Different indices near the same hole are not automatically treated as duplicates.
Two groups with no shared indices can still be false matches to text, rulers or anatomy.

`review_priority` suggests where to start inspection. `preferred` is not an accepted
finding; `alternative` competes for preferred spots; `fallback` has insufficient support
for preference. A group can be geometrically good yet receive fallback priority. Scores
are ranking heuristics, not calibrated probabilities, and every result requires review.

## Weak evidence, missing marks and distorted scans

- `poor_geometry_fallback`: the normalized fit error exceeds the ordinary bound but is
  within the looser retention bound. Unequal axis scales, shear, perspective distortion
  or unrelated spots can cause this. The detector fits only one common scale factor.
- `weak_spot_evidence`: at least one spot in the best explanation scores below 0.25.
  This can be a faint real mark or a distractor; a high group score cannot certify it.
- Guided local searching can recover A or D for a proposed B/C anchor pair. It does not
  support all four missing-candidate cases. The four marks may exist in the pixels while
  the procedure still fails to complete a group. See algorithm stage 2.
- `not_found` means no complete group survived this search. Retained candidates remain
  available; it does not prove that the image lacks fiducials.
- For Michigan extra side marks, inspect the outer four corners explicitly. The warning
  does not implement or certify that choice. Oregon optical circle/cross processing has
  synthetic smoke coverage, not validated localization on real films.

## Incomplete search

`truncated=True` reports a candidate/search/output limit event. Inspect the warnings and
consider increasing the appropriate limit; omitted groups must not be interpreted as absent.
Even without a reported limit event, fixed anchor-span and neighbor assumptions restrict
the search. Small nested patterns and crowded regions can be missed.

In particular, nearest-neighbor discovery can omit a compatible template explanation for
four spots already found. Development diagnostics recovered additional explanations by
refitting those four points alone or increasing `neighbors` from two to four. Exhaustively
refitting each discovered group against every template/assignment remains follow-up
[issue #2](https://github.com/bolton-brush/corner-fiducials/issues/2).
A single surviving template ID therefore does not certify provenance.

## Measurement and accuracy

`pixels_per_mm` is a provisional scale from a geometric fit to the film marks. It is not
independent scanner calibration or anatomical magnification correction. No independent
real-image accuracy study covers all supported patterns and A/B/C/D labels. The development
pilot and synthetic tests described in [validation.md](validation.md) cannot supply that
accuracy estimate.
