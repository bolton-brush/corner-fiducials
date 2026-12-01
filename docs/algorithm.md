# How the detector works

`detect(image)` searches a grayscale image for four reference marks whose positions match a
known punching template. A **fiducial** is a reference mark on the film; a **candidate** is
an image location that looks like such a mark. A **hypothesis** assigns four candidates to
the template's A, B, C and D labels. It remains a proposal for a person to check.

The reference is *Scaled Measurements from the AAOF Legacy Collection Images*, v1.9
(2022-02-28). It supplies four millimetre coordinates for each documented pattern.
[Template sources](templates.md) explains how to obtain the reference and which collections
share a pattern. A/B/C/D refer to those four reference locations, not fixed corners of the
array passed to the library. Rotating an image does not rename its reference marks.

The algorithm has five sequential stages. It uses image filters and geometric fits, with
no trained model, random sampling or external service. [API documentation](api.md) explains
the objects returned after these stages.

## 1. Find possible marks across the image

1. Copy and normalize the pixel intensities using the 1st and 99.7th percentiles. If these
   are equal, use the minimum and maximum instead. A constant image yields no candidates.
2. At several sizes, subtract a broadly Gaussian-blurred image from a narrowly blurred one.
   This difference emphasizes small spots. Search for both bright and dark local peaks.
3. Score each peak using its contrast against a surrounding ring, background variation,
   elongation and consistency across directions. Text and anatomy can also score well.
4. Allocate candidate slots across image regions and suppress very close repeated responses.
   Keep at most `max_candidates` locations in native input pixels. The scale stored as
   `Candidate.radius` describes the filter, not a measured hole radius.

The same filters process the Oregon optical circle/cross marks. There is no separate,
validated classifier for those marks.

## 2. Search locally for a mark missed in stage 1

A **weak spot** here means a possible mark whose local contrast was insufficient for it to
survive the whole-image search. It does not mean that a hole is physically missing.

1. Take ordered pairs from the 24 highest-scoring candidates as possible template locations
   B and C. Predict A and D for each template, including reflected placements.
2. If an existing third candidate supports A, search a window around predicted D. If it
   supports D, search around predicted A. Rank and merge nearby windows, then search at
   most `guided_windows` windows (24 by default).
3. Normalize each window from the original pixels and look again for bright/dark peaks.
   Add observed peaks to the candidate list, reserving space within `max_candidates`.
   Never add the predicted window center merely because the template expects a mark there.

**Recovery is limited to A or D for a proposed B/C assignment.** The procedure does not seed
windows from A/D to recover a missing B or C. In the Bolton-Brush synthetic regression,
removing A or D from the initial candidates permits recovery; removing B or C does not,
even though all four marks remain in the image. Near-symmetric patterns may permit other
assignments, so this is a limitation of the search procedure, not a universal guarantee of
recovery or failure for every image. `guided_windows=0` disables this stage.

## 3. Compare four observed candidates with each template

1. Treat every sufficiently separated ordered pair of candidates as B and C. The minimum
   B–C distance defaults to 18% of the shorter image dimension. Convert the reference's
   Cartesian coordinates (y upward) to image coordinates (y downward).
2. Place each template on that B/C pair using translation, rotation and one common scale
   factor for both axes. Try both the original and a mirror-reflected template. Predict
   A and D, then consider up to `neighbors` nearby candidates at each prediction.
3. Reject combinations with repeated candidates, a collapsed polygon or a crossed A–B–C–D
   boundary. Fit all four remaining points by least squares using the same translation,
   rotation and uniform scale model. Returned point coordinates remain observed candidate
   locations; the fit does not move them to the template predictions.
4. Measure the difference between the fitted reference locations and observed candidates.
   `geometry_error` is their root-mean-square (RMS) distance divided by the observed points'
   RMS distance from their center (with a minimum denominator of one pixel). Smaller is better.
   Multiply the mean candidate appearance score by `exp(-0.5 * (geometry_error / 0.018)**2)`
   to obtain the hypothesis ranking score. This score is not a probability.

This fit is a **similarity transform**: it preserves angles and ratios of lengths. With
`max_geometry_error=0.035`, fits above 0.035 and at most `fallback_geometry_error=0.075`
are retained with `poor_geometry_fallback`. These are four-point proposals whose shape
matches less well, kept for inspection when a stronger match is unavailable. Fits above
0.075 are discarded by default.

The detector does not fit **anisotropic scaling** (different horizontal and vertical scale
factors), **geometric shear** (slanting a shape by shifting one coordinate in proportion to
the other), or **perspective projection** (a projective mapping in which scale varies across
the plane). Such distortions can increase the residual or prevent a match. The reference
PDF also describes calibration using a more general affine mapping; this detector does
not implement that calibration. Its fitted `pixels_per_mm` is provisional film scale,
not a validated anatomical measurement scale.

Identical coordinate tables are fitted once, with all associated collection IDs retained.
There are eight distinct coordinate tables among the ten collection entries; this step
identifies compatible geometry, not which collection supplied the image.

## 4. Combine explanations of the same four observed spots

A **group** is a set of four candidate indices, regardless of their proposed A/B/C/D order.
Several hypotheses can explain the same group with different names or template tables.
For each group:

1. Choose the hypothesis with the lowest geometry error as `best`.
2. Retain other explanations whose error is within a tolerance of that best error as
   `alternatives`. The tolerance is the larger of `ambiguity_margin` and
   `label_noise_pixels / max(1, best.pixels_per_mm * 150)`; 150 is a fixed millimetre
   reference length used by this heuristic, not a measured dimension of the group.
3. If those explanations assign different letters to the spots, mark the names ambiguous
   and expose `named_points=None`. For example, the almost rectangular Iowa pattern can
   fit several rotations/reflections nearly equally well. This is symmetry of the four-point
   shape, not symmetry of the skull.
4. Sort groups by their best hypothesis score and retain at most `max_sets` groups. Record
   which returned groups share candidate indices in `conflicts_with`.

Two punchings on one film can produce two real groups and also false combinations using
some spots from each. Shared spots flag competing explanations; disjoint groups are not
thereby proven real. The matcher can also miss a compatible template explanation because
it considers only a bounded number of A/D neighbors. A unique surviving ID is not proof of
collection origin. See [uncertainty](uncertainty.md) and follow-up issue #2.

## 5. Suggest groups to inspect first

Review prioritization is the final algorithm stage. It changes neither coordinates nor
the retained hypotheses.

1. Compute a cutoff: the larger of `preferred_min_score` (0.90) and
   `preferred_relative_score` (0.90) times the highest returned score.
2. Make a group eligible only if its score strictly exceeds the cutoff, its geometry error
   is at most `max_geometry_error`, and it has no `weak_spot_evidence` warning.
3. Connect eligible groups that share a candidate. Choose a subset with no shared candidates
   that maximizes the sum of `score - cutoff`. With more than 20 eligible groups, use a
   deterministic greedy selection instead and report `joint_preference_optimization_limited`.
4. Mark selected groups `preferred`; mark other groups sharing their candidates `alternative`;
   mark the rest `fallback`. These review priorities differ from the geometry warning
   `poor_geometry_fallback`: a good geometric fit can still receive fallback review priority.

The suggestion may prefer two separate groups over a higher-scoring false combination that
shares points with both. It may also prefer distractors or overlook a real group with weak
appearance. These engineering cutoffs were informed by a small development pilot; they
have not been calibrated on an independent test set. An empty preference list means inspect
all retained groups manually, not that no marks were found.

## Search limits and repeatability

Candidate, window, neighbor, hypothesis and output bounds keep the search finite. Reported
limit events set `truncated` and warnings; a false value does not certify exhaustive search
because the fixed neighbor/span assumptions still apply. No complete match produces
`status='not_found'` with the retained spot candidates, rather than invented coordinates.
All returned groups require review.

Fixed pixels, configuration and dependency versions produce deterministic results. Filter
rounding and ties can change with dependency versions; record those versions when comparing
runs. Synthetic tests check implementation behavior, not accuracy on real radiographs.
