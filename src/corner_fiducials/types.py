"""Public, structured result objects. Scores are heuristics, never probabilities."""

from __future__ import annotations
from dataclasses import asdict, dataclass, field
from typing import Any, Optional


@dataclass(frozen=True)
class Point:
    """A location in the caller's image coordinate system.

    Attributes
    ----------
    x, y : float
        Zero-based native pixels: x rightward and y downward.
    """
    x: float
    y: float


@dataclass(frozen=True)
class Candidate:
    """A possible reference mark, not a confirmed detection.

    Attributes
    ----------
    x, y : float
        Zero-based native input pixels, x right/y down.
    score : float, default 1.0
        Local appearance ranking value in [0, 1], not correctness probability.
    radius : float, default 1.0
        Positive filter scale in pixels, not a measured hole radius.
    polarity : str, default 'unknown'
        Extracted values: bright, dark, bright-guided or dark-guided.
        Custom callers may supply any string.

    Notes
    -----
    Construction converts numeric fields to Python floats and requires string
    polarity. match_candidates checks finite values, ranges and image bounds.
    """
    x: float
    y: float
    score: float = 1.0
    radius: float = 1.0
    polarity: str = "unknown"

    def __post_init__(self):
        # Caller-created candidates often contain NumPy scalars. Keep JSON output portable.
        for name in ("x", "y", "score", "radius"):
            object.__setattr__(self, name, float(getattr(self, name)))
        if not isinstance(self.polarity, str):
            raise TypeError("polarity must be a string")


@dataclass(frozen=True)
class Hypothesis:
    """One tentative template/letter assignment to four observed spots.

    Attributes
    ----------
    template_types : tuple of str
        Compatible selected catalogue IDs, including shared-pattern aliases.
    fiducials : dict of str to Point
        A/B/C/D to observed image locations, not fitted template positions.
    candidate_indices : tuple of int
        Indices into DetectionResult.candidates in A/B/C/D order.
    geometry_error : float
        RMS fit residual divided by observed RMS radius about the center,
        with minimum denominator one pixel. Lower is better.
    score : float
        Mean spot appearance times geometric agreement; not a probability.
    pixels_per_mm : float
        Uniform scale of the reference-to-image similarity fit.
    rotation_degrees : float
        Fit angle after y-axis conversion and optional reflection. Positive
        angles turn clockwise in image y-down coordinates.
    reflected : bool
        Whether the y-converted reference was complex-conjugated before fitting.
    scale_is_provisional : bool, default True
        Scale is not independently validated anatomical calibration.
    """
    template_types: tuple[str, ...]
    fiducials: dict[str, Point]
    candidate_indices: tuple[int, ...]  # A,B,C,D order, not screen corners
    geometry_error: float
    score: float
    pixels_per_mm: float
    rotation_degrees: float
    reflected: bool
    scale_is_provisional: bool = True


@dataclass(frozen=True)
class FiducialSet:
    """Competing explanations of the same four observed candidate indices.

    Attributes
    ----------
    best : Hypothesis
        Explanation with the lowest retained geometry error in this group.
    alternatives : tuple of Hypothesis
        Close competing letter/template assignments to these same four spots.
    template_types : tuple of str
        Union of IDs across best and retained alternatives.
    label_status : str
        distinguishable, ambiguous, or unresolved_due_to_limits. Only the first
        exposes named_points; distinguishability is not verified physical identity.
    template_status : str
        ambiguous for several source IDs, otherwise distinguishable. Shared
        collection aliases can cause ambiguity even for one coordinate table.
    conflicts_with : tuple of int
        Zero-based indices of other returned sets sharing candidate indices.
    warnings : tuple of str
        Group-level uncertainty/limit conditions; see docs/api.md.
    requires_review : bool, default True
        A person must inspect the proposal, including preferred groups.
    review_priority : str, default 'fallback'
        preferred, alternative or fallback: suggested inspection order only.
    preference_reason : str
        Machine-readable explanation of review priority.

    Notes
    -----
    Field bindings are frozen; nested dictionaries remain ordinary dictionaries.
    Treat returned records as read-only.
    """
    best: Hypothesis
    alternatives: tuple[Hypothesis, ...]
    template_types: tuple[str, ...]
    label_status: str
    template_status: str
    conflicts_with: tuple[int, ...] = ()
    warnings: tuple[str, ...] = ()
    requires_review: bool = True

    review_priority: str = "fallback"
    preference_reason: str = "not_prioritized"

    @property
    def template_type(self) -> Optional[str]:
        """Return the sole compatible source ID, or None when several remain.

        This convenience property does not establish the image's collection origin.
        """
        return self.template_types[0] if len(self.template_types) == 1 else None

    @property
    def named_points(self) -> Optional[dict[str, Point]]:
        """Return the best A/B/C/D mapping only when labels are distinguishable.

        Returns
        -------
        dict of str to Point or None
            None for ambiguous names or unresolved search limits. A non-None mapping
            still requires review and is not independently verified physical identity.
        """
        return self.best.fiducials if self.label_status == "distinguishable" else None


@dataclass(frozen=True)
class DetectionResult:
    """Retained evidence and four-mark proposals for one input image.

    Attributes
    ----------
    image_shape : tuple of int
        Caller array (height, width); coordinates use these exact axes.
    status : str
        not_found (no groups), multiple_candidates (several), uncertain (one
        with group warnings), or candidate (one without group warnings).
    sets : tuple of FiducialSet
        Possible groups ordered by best-hypothesis score, not confirmed punches.
    candidates : tuple of Candidate
        Retained mark evidence, including when no complete group matches.
    warnings : tuple of str
        Result-level cautions. Also inspect each group's warnings.
    requires_review : bool, default True
        Results are for human review, not automatic acceptance.
    experimental : bool, default True
        Real-image accuracy has not been independently established.
    truncated : bool, default False
        A reported candidate/search/output limit event occurred. False does
        not certify exhaustive search under fixed neighbor/span assumptions.
    """
    image_shape: tuple[int, int]
    status: str
    sets: tuple[FiducialSet, ...]
    candidates: tuple[Candidate, ...]
    warnings: tuple[str, ...] = ()
    requires_review: bool = True
    experimental: bool = True
    truncated: bool = False

    @property
    def preferred_set_indices(self) -> tuple[int, ...]:
        """Return zero-based indices of preferred groups in the full sets tuple.

        An empty tuple does not mean there are no detected proposals. Preferences
        suggest review order and never certify a group as correct.
        """
        return tuple(
            i for i, s in enumerate(self.sets) if s.review_priority == "preferred"
        )

    def to_dict(self) -> dict[str, Any]:
        """Convert all result records to nested JSON-serializable Python values.

        Returns
        -------
        dict
            Dataclass fields plus preferred_set_indices, and per-group named_points
            and template_type. Ambiguous convenience values are None (JSON null).
            Tuples are accepted by json.dumps and serialize as JSON arrays.
        """
        result = asdict(self)
        result["preferred_set_indices"] = list(self.preferred_set_indices)
        for record, group in zip(result["sets"], self.sets):
            record["named_points"] = (
                {k: asdict(v) for k, v in group.named_points.items()}
                if group.named_points is not None
                else None
            )
            record["template_type"] = group.template_type
        return result


@dataclass(frozen=True)
class DetectorConfig:
    """Immutable extraction, matching and review-preference settings.

    Attributes
    ----------
    scales : tuple of float
        Positive finite Gaussian scales; default (0.5, 0.8, 1.2, 2, 3.5, 6).
        Multiply by min(height, width)/1100; sigma is at least 0.5 pixel.
    max_candidates : int, default 240
        Retained spot budget, 4 through 2000.
    max_sets : int, default 8
        Positive maximum number of returned four-spot groups.
    neighbors : int, default 2
        Nearby alternatives at each predicted A/D, 1 through 4.
    min_span_fraction : float, default 0.18
        Minimum B/C separation as fraction of shorter array dimension, in (0, 1).
    max_geometry_error : float, default 0.035
        Positive ordinary normalized RMS fit-error bound, at most fallback bound.
    fallback_geometry_error : float, default 0.075
        Maximum retained error, at least ordinary bound and strictly below 0.5.
    ambiguity_margin : float, default 0.004
        Nonnegative finite error margin for close competing explanations.
    label_noise_pixels : float, default 1.5
        Nonnegative finite localization tolerance for heuristic name ambiguity.
        Error tolerance is max(ambiguity_margin, label_noise_pixels /
        max(1, best.pixels_per_mm * 150)); 150 is a fixed reference length in mm.
    max_hypotheses : int, default 4096
        Positive retained hypothesis bound, applied after each coordinate table.
    guided_windows : int, default 24
        Local search-window budget, 0 through 256; zero disables guidance.
        Only A/D windows are searched for a proposed B/C anchor assignment.
    preferred_min_score : float, default 0.90
        Absolute preference cutoff in [0, 1].
    preferred_relative_score : float, default 0.90
        Cutoff multiplier on the best returned score, in [0, 1].

    Raises
    ------
    ValueError
        If supplied field values violate the documented ranges.

    Notes
    -----
    Cutoffs and ambiguity tolerances are engineering heuristics, not calibrated
    acceptance limits. See docs/algorithm.md for the five processing stages.
    """
    scales: tuple[float, ...] = (0.5, 0.8, 1.2, 2.0, 3.5, 6.0)
    max_candidates: int = 240
    max_sets: int = 8
    neighbors: int = 2
    min_span_fraction: float = 0.18
    max_geometry_error: float = 0.035
    fallback_geometry_error: float = 0.075
    ambiguity_margin: float = 0.004
    label_noise_pixels: float = 1.5
    max_hypotheses: int = 4096
    guided_windows: int = 24
    preferred_min_score: float = 0.90
    preferred_relative_score: float = 0.90

    def __post_init__(self):
        for name in ("preferred_min_score", "preferred_relative_score"):
            value = getattr(self, name)
            if (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not 0 <= value <= 1
            ):
                raise ValueError(name + " must be a finite number in [0,1]")
        for name in ("max_candidates", "max_sets", "neighbors", "max_hypotheses"):
            value = getattr(self, name)
            if type(value) is not int or value <= 0:
                raise ValueError(name + " must be a positive integer")
        if type(self.guided_windows) is not int or not 0 <= self.guided_windows <= 256:
            raise ValueError("guided_windows must be 0..256")
        if self.max_candidates < 4 or self.max_candidates > 2000:
            raise ValueError("max_candidates must be 4..2000")
        if self.neighbors > 4:
            raise ValueError("neighbors must be at most 4")
        import math

        if not self.scales or any(not math.isfinite(s) or s <= 0 for s in self.scales):
            raise ValueError("scales must be finite and positive")
        if not 0 < self.min_span_fraction < 1:
            raise ValueError("min_span_fraction must be between 0 and 1")
        if not 0 < self.max_geometry_error <= self.fallback_geometry_error < 0.5:
            raise ValueError("Invalid geometry tolerances")
        if not math.isfinite(self.ambiguity_margin) or self.ambiguity_margin < 0:
            raise ValueError("Invalid ambiguity margin")
        if not math.isfinite(self.label_noise_pixels) or self.label_noise_pixels < 0:
            raise ValueError("Invalid label noise")
