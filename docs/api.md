# Python API

The library searches a 2-D grayscale image for four reference marks that fit a documented
AAOF punching pattern. It returns possible groups and their competing explanations for
human inspection. A candidate is one possible mark; a hypothesis assigns four candidates
to the reference labels A/B/C/D; a `FiducialSet` combines explanations of the same four spots.
See [templates.md](templates.md) for the reference document and collection aliases.

## Start with `detect`

```python
import json
import numpy as np
from corner_fiducials import detect

# Replace this blank example with an already decoded grayscale array.
pixels = np.zeros((100, 100), dtype=np.uint16)
result = detect(pixels)
print(result.status)  # 'not_found' for this blank image
print(json.dumps(result.to_dict()))

for group in result.sets:
    if group.named_points is not None:
        print(group.named_points['A'])
    else:
        print(group.best.fiducials, group.alternatives)  # tentative names
```

`detect(image, *, templates=None, config=None) -> DetectionResult` extracts candidates,
optionally searches local windows for missed marks, matches four-point shapes, groups
explanations and assigns review priorities. It does not read/write files, orient the image
from metadata or perform network requests. It never modifies the supplied pixels.

| Parameter | Meaning |
|---|---|
| `image` | NumPy array with shape `(height, width)`, both at least 24, and finite real integer or floating values. uint8, uint16 and float arrays are tested. Read-only and non-contiguous arrays are accepted. Filenames, RGB/multiframe arrays, bool/complex/object arrays, NaN and infinity are rejected. |
| `templates` | `None` for all ten source entries, one ID string, or an iterable of IDs from `get_templates()`. An unknown ID or empty selection raises `ValueError`, including on blank images. |
| `config` | `DetectorConfig` instance, or `None` for defaults. |

Unsupported image object/dtype raises `TypeError`; invalid shape/nonfinite pixels raises
`ValueError`. `DetectorConfig` validates its values on construction. A valid image with no
complete match returns `not_found`, not an exception.

All point coordinates refer to the exact array passed in: zero-based x increases rightward,
y downward, in native pixels. File decoding, TIFF/EXIF orientation and color conversion
belong to the caller. A/B/C/D are reference mark names; they can move to different screen
corners when the image rotates or reflects.

## Other public functions and catalogue

`find_candidates(image, *, config=None) -> tuple[Candidate, ...]` performs only whole-image
spot extraction. Image/config rules are the same as for `detect`. It does not perform local
guided searches, fit templates or return group warnings. An empty tuple is a valid result.
If the returned count reaches `max_candidates`, extraction may have omitted spots.

`match_candidates(candidates, image_shape, *, templates=None, config=None) -> DetectionResult`
lets callers provide an iterable of `Candidate` objects. It fits templates, groups
explanations and suggests review priorities without accessing pixels or recovering missing
marks. `image_shape` must contain two positive integers `(height, width)`. Each candidate
must have finite coordinates inside the array, finite `score` in `[0, 1]` and finite positive
`radius`; invalid values raise `ValueError`, non-Candidate items raise `TypeError`.
Inputs above `max_candidates` are sorted/capped with a warning. Hypothesis indices refer to
`result.candidates`, which may differ from the input list after that cap.

`get_templates(names=None) -> tuple[Template, ...]` returns all entries, one ID, or a selection
of IDs. Catalogue order is preserved, duplicate requested IDs are collapsed, and unknown
IDs or an empty selection raise `ValueError`. `TEMPLATES` is the tuple of all ten entries.
It contains eight unique coordinate tables; matching groups the exactly identical three
collection entries. The collection IDs remain supported selectors and provenance aliases.

`Template` has `id`, `collection`, `coordinates_mm`, `pdf_pages`, `nominal_dpi` and `notes`.
`coordinates_mm` is four `(x, y)` pairs in A/B/C/D order with Cartesian y upward;
`pdf_pages` counts PDF pages including the cover. `nominal_dpi` is source scan metadata,
not the pixel scale of an arbitrary resized array. `points()` returns a fresh float NumPy
array with shape `(4, 2)` in those original reference axes and millimetres.

## Public data records

Records are dataclasses with frozen field bindings; nested dictionaries are ordinary mutable
Python dictionaries. Treat returned records as read-only. The package root exports every
class described here, as well as the functions and `TEMPLATES` above.

### `Point` and `Candidate`

`Point(x, y)` holds an image location in native pixels.
`Candidate(x, y, score=1.0, radius=1.0, polarity='unknown')` holds possible mark evidence.
Numeric candidate fields are converted to Python floats. Matching validates their ranges;
construction alone does not validate finite values or image bounds. `score` is a local
appearance heuristic, and `radius` is a filter scale in pixels, not measured hole size.
Extractor polarities are `bright`, `dark`, `bright-guided` and `dark-guided`; custom callers
may supply any string, including the default `unknown`.

### `DetectionResult`

| Member | Meaning |
|---|---|
| `image_shape` | `(height, width)` of the caller's array. |
| `status` | `not_found`: no complete group; `multiple_candidates`: more than one group; `uncertain`: one group with group warnings; `candidate`: one group without group warnings. None is an acceptance decision. Result-level warnings still apply. |
| `sets` | Tuple of retained `FiducialSet` proposals, sorted by best-hypothesis score. It is not a count of real punchings. |
| `candidates` | Retained spot evidence, also returned when no group matches. |
| `warnings` | Result-level warning strings; inspect group warnings as well. |
| `truncated` | A reported candidate/search/output limit event occurred. `False` does not certify exhaustive search; fixed neighbor/span assumptions still restrict it. |
| `requires_review`, `experimental` | Both are `True` for detector results in this PoC. |
| `preferred_set_indices` | Tuple of zero-based indices into the full `sets` tuple that have `review_priority='preferred'`; it can be empty even when groups exist. |
| `to_dict()` | Returns nested Python records accepted by `json.dumps`, including `preferred_set_indices`, each group's `named_points` and `template_type`. JSON represents tuples as arrays and `None` as null. |

### `Hypothesis`

A hypothesis is one tentative template and letter assignment to four observed spots.

| Member | Meaning |
|---|---|
| `fiducials` | Dictionary from A/B/C/D to `Point`. These coordinates are observed candidate locations, not the fitted template positions. |
| `candidate_indices` | Indices into `result.candidates` in A/B/C/D order. |
| `template_types` | Tuple of compatible selected source IDs; identical tables may have several collection aliases. |
| `geometry_error` | RMS distance of fitted reference points from observed points, divided by observed RMS radius about their center (minimum denominator one pixel). |
| `score` | Mean appearance score multiplied by a geometry-agreement factor. A ranking value, not probability. |
| `pixels_per_mm` | Uniform scale from the four-point fit. |
| `rotation_degrees` | Angle of the fitted complex coefficient after reference y-axis conversion and optional reflection; in image y-down axes a positive angle turns clockwise. |
| `reflected` | Whether the y-converted reference was complex-conjugated before fitting. This is a template explanation, not inferred anatomical orientation. |
| `scale_is_provisional` | `True`; the scale is not independently validated calibration. |

### `FiducialSet`

`best` is the retained explanation with lowest geometry error for these four candidate
indices. `alternatives` contains close competing template/name explanations, not other
four-point groups. `template_types` is their union. `template_status` is `ambiguous` when
that union has more than one source ID, including aliases of an identical table; otherwise
it is `distinguishable`. `template_type` returns the sole ID or `None` for several IDs.
Neither field identifies the study collection.

`label_status` is `ambiguous` if close explanations assign letters differently,
`unresolved_due_to_limits` if reported search/output limits prevent certification, or
`distinguishable` otherwise. `named_points` returns `best.fiducials` only for the last case;
it returns `None` for the other two. `best.fiducials` is still available when names are
ambiguous, but must be read as tentative. Distinguishability within this search is not
independent proof of physical mark identity.

`conflicts_with` lists zero-based indices of other returned sets sharing spots.
`warnings` gives group-specific cautions and `requires_review` stays `True`.
`review_priority` is `preferred`, `alternative` or `fallback`; `preference_reason` explains
that suggestion. Algorithm stage 5 describes the exact cutoff/selection rules. No preferred
group is automatically accepted and the full retained `sets` tuple remains available.

## `DetectorConfig`

Construct with keyword arguments, for example `DetectorConfig(guided_windows=0, neighbors=4)`.
The following defaults and units describe the implementation, not independently calibrated
acceptance criteria. Invalid values raise `ValueError`.

| Field | Default | Effect / accepted range |
|---|---|---|
| `scales` | `(0.5, 0.8, 1.2, 2, 3.5, 6)` | Positive finite Gaussian filter scales. Each is multiplied by `min(height,width)/1100`; sigma is at least 0.5 pixel. Nonempty. |
| `max_candidates` | 240 | Candidate budget, integer 4–2000. |
| `max_sets` | 8 | Maximum returned groups, positive integer. |
| `neighbors` | 2 | Nearby candidate alternatives per predicted A/D, integer 1–4. |
| `min_span_fraction` | 0.18 | Minimum B–C anchor distance as fraction of shorter array dimension; strictly between 0 and 1. |
| `max_geometry_error` | 0.035 | Ordinary normalized fit-error bound, positive and no larger than fallback bound. |
| `fallback_geometry_error` | 0.075 | Maximum retained fit error, at least ordinary bound and strictly below 0.5. |
| `ambiguity_margin` | 0.004 | Nonnegative finite fit-error margin for competing explanations. |
| `label_noise_pixels` | 1.5 | Nonnegative finite localization tolerance used in the heuristic ambiguity margin; see algorithm stage 4. |
| `max_hypotheses` | 4096 | Positive integer; retained hypothesis bound applied after each distinct template table is processed. |
| `guided_windows` | 24 | Integer 0–256; local search-window budget. Zero disables guided searching. Recovery only searches A/D for a proposed B/C assignment. |
| `preferred_min_score` | 0.90 | Absolute review-preference cutoff, finite number in `[0,1]`. |
| `preferred_relative_score` | 0.90 | Cutoff multiplier on best returned score, finite number in `[0,1]`. |

## Warnings and caller decisions

Warnings are machine-readable strings describing observed search conditions, not diagnoses.

| Warning / family | What the caller should inspect |
|---|---|
| `fewer_than_four_candidates`, `no_anchor_with_required_span`, `no_complete_pdf_template_match_candidates_preserved` | Retained candidate evidence; no full group survived. |
| `candidate_limit_reached`, `candidate_budget_saturated`, `set_limit_reached`, `search_or_output_truncated`, `guided_search_limit_reached` | Limits and omitted possibilities. |
| `bounded_geometry_guided_local_search_used` | The detector searched locally as well as globally; pixel peaks, not predictions, were added. |
| `template_identity_ambiguous`, `fiducial_names_ambiguous`, `naming_not_certified_under_search_limits` | Competing IDs/letters and nullable convenience fields. |
| `poor_geometry_fallback`, `weak_spot_evidence` | Shape mismatch or at least one low-appearance-score spot. |
| `shares_points_with_alternative_sets`, `multiple_punch_sets_or_competing_explanations_not_confirmed` | Shared-spot conflicts and possible false combinations. |
| `verify_outermost_corners_when_extra_side_marks_exist`, `optical_circle_cross_appearance_not_clinically_validated` | Michigan outer-corner rule or experimental optical appearance. |
| `joint_preference_optimization_limited` | More than 20 eligible groups required greedy preference selection. |
| `no_preferred_set_all_hypotheses_require_manual_inspection` | Inspect retained groups even though none was preferred. |
| `review_preferences_are_uncalibrated_not_confirmed_detections`, `experimental_scores_are_not_calibrated_probabilities` | Scores and preferences do not establish correctness. |

[uncertainty.md](uncertainty.md) explains these risks in context;
[validation.md](validation.md) distinguishes synthetic checks from real-image evidence.
