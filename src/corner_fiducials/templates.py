"""The ten coordinate tables documented in AAOF Scaled Measurements v1.9."""

from __future__ import annotations
import json
from dataclasses import dataclass
from importlib.resources import files
import numpy as np


@dataclass(frozen=True)
class Template:
    """One source collection entry describing a four-mark reference pattern.

    Attributes
    ----------
    id : str
        Public catalogue selector, not a certified image-origin label.
    collection : str
        Historical study/collection using the pattern.
    coordinates_mm : tuple of tuple of float
        Four (x, y) pairs in A/B/C/D order, original Cartesian y-up millimetres.
    pdf_pages : tuple of int
        One-based source PDF pages including the cover.
    nominal_dpi : int
        Source scan metadata, not scale of arbitrary resized arrays.
    notes : str
        Collection-specific scope and interpretation cautions.

    Notes
    -----
    Several entries share an identical coordinate table. Matching fits that
    geometry once and retains the selected collection IDs as aliases.
    """
    id: str
    collection: str
    coordinates_mm: tuple[tuple[float, float], ...]
    pdf_pages: tuple[int, ...]
    nominal_dpi: int
    notes: str

    def points(self) -> np.ndarray:
        """Return an independent copy of the four reference coordinates.

        Returns
        -------
        numpy.ndarray
            Float array of shape (4, 2), A/B/C/D order, in original millimetres with
            Cartesian y upward. Editing it does not change the catalogue.
        """
        return np.array(self.coordinates_mm, dtype=float)


_DATA = json.loads(
    files("corner_fiducials.data")
    .joinpath("templates.json")
    .read_text(encoding="utf-8")
)
TEMPLATES = tuple(
    Template(
        r["id"],
        r["collection"],
        tuple(tuple(r["coordinates_mm"][k]) for k in "ABCD"),
        tuple(r["pdf_pages"]),
        r["nominal_dpi"],
        r["notes"],
    )
    for r in _DATA["templates"]
)
SOURCE = _DATA["source"]


def get_templates(names=None) -> tuple[Template, ...]:
    """Select reference catalogue entries in their original catalogue order.

    Parameters
    ----------
    names : str or iterable of str, optional
        One ID or a nonempty selection of IDs. None returns TEMPLATES. Repeated
        IDs are collapsed. Entries include collection aliases of shared shapes.

    Returns
    -------
    tuple of Template
        Selected entries, with original millimetre coordinates and source notes.

    Raises
    ------
    ValueError
        If any ID is unknown or the selection is empty.

    Examples
    --------
    >>> get_templates('bolton_brush')[0].id
    'bolton_brush'
    """
    if names is None:
        return TEMPLATES
    if isinstance(names, str):
        names = [names]
    wanted = set(names)
    unknown = wanted - {t.id for t in TEMPLATES}
    if unknown:
        raise ValueError("Unknown template IDs: " + ", ".join(sorted(unknown)))
    result = tuple(t for t in TEMPLATES if t.id in wanted)
    if not result:
        raise ValueError("At least one template is required")
    return result
