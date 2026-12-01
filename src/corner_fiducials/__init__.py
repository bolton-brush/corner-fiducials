"""Deterministic, pixel-array-only AAOF fiducial hypotheses. No image-file I/O or GUI."""

from dataclasses import replace
from .types import (
    Candidate,
    DetectorConfig,
    DetectionResult,
    FiducialSet,
    Hypothesis,
    Point,
)
from .templates import Template, TEMPLATES, get_templates
from .candidates import find_candidates
from .matching import match_candidates
from .guidance import augment_candidates

__version__ = "0.1.0a2"


def detect(image, *, templates=None, config=None):
    """Propose four-mark groups matching documented AAOF reference patterns.

    Parameters
    ----------
    image : numpy.ndarray
        Finite real integer/float grayscale array, shape (height, width), each
        dimension at least 24. Read-only and non-contiguous arrays are accepted.
        Caller pixels are never modified. No file decoding or orientation is done.
    templates : str or iterable of str, optional
        Catalogue IDs to consider; None selects all entries. Collection aliases
        with identical coordinates describe one geometric pattern.
    config : DetectorConfig, optional
        Extraction, search and review-priority settings; None uses defaults.

    Returns
    -------
    DetectionResult
        Retained candidates, proposed groups, alternatives, review priorities,
        warnings and limits. Coordinates are native zero-based input pixels,
        x right/y down. Every group requires review. No complete fit yields
        status='not_found' and an empty sets tuple, with candidates retained.

    Raises
    ------
    TypeError
        If image is not a NumPy array or has an unsupported dtype.
    ValueError
        If shape/pixels are invalid, or template IDs are unknown/empty.

    Notes
    -----
    Guided local searching proposes B/C anchors and searches only A/D windows;
    missing B/C candidates need not be recovered. A/B/C/D are reference labels,
    not fixed screen corners. Scores are heuristics, not probabilities.

    Examples
    --------
    >>> import numpy as np
    >>> detect(np.zeros((100, 100), dtype=np.uint16)).status
    'not_found'
    """
    cfg = config or DetectorConfig()
    # Validate requested template IDs even on blank images.
    template_ids = tuple(t.id for t in get_templates(templates))
    candidates = find_candidates(image, config=cfg)
    candidates, guided, limited = augment_candidates(
        image, candidates, template_ids, cfg
    )
    result = match_candidates(
        candidates, image.shape, templates=template_ids, config=cfg
    )
    if guided:
        warnings = result.warnings + ("bounded_geometry_guided_local_search_used",)
        if limited:
            warnings += ("guided_search_limit_reached",)
            groups = tuple(
                replace(
                    s,
                    label_status="unresolved_due_to_limits",
                    warnings=s.warnings + ("naming_not_certified_under_search_limits",),
                )
                for s in result.sets
            )
            result = replace(result, sets=groups, truncated=True)
        result = replace(result, warnings=warnings)
    return result


__all__ = [
    "detect",
    "find_candidates",
    "match_candidates",
    "get_templates",
    "TEMPLATES",
    "Template",
    "Candidate",
    "DetectorConfig",
    "DetectionResult",
    "FiducialSet",
    "Hypothesis",
    "Point",
]
