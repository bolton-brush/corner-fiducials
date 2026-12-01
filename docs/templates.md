# Reference shapes and their source

The detector compares four observed image marks with reference coordinates in millimetres.
A **template** is the four-point pattern made by a punching device (or the optical marking
pattern for early Oregon films). A **collection** is the historical study that supplied an
image. Several collections used the same pattern, so a geometric match cannot identify
the collection.

## Obtain the source document

The catalogue was transcribed from *Scaled Measurements from the AAOF Legacy Collection
Images*, **v1.9, 2022-02-28**, published by the AAOF Legacy Collection. The official download is
[AAOFScaledMeasurement.pdf](https://www.aaoflegacycollection.org/AAOF_Images/AAOFScaledMeasurement.pdf).
That URL currently serves a newer cover version (v2.1, 2025-12-12), so it must not be described
as an exact copy of the v1.9 source. For the historical v1.9 file, request that version from
the AAOF Legacy Collection using the contact details on its website or from a maintainer
who has the source copy. The historical file is not bundled in this repository.

The exact source used has SHA256
`f9ea054283a0f6ea17fed1bd2185c7af0c1991898ce7a579c726c484ca15ea8c`.
Its title, version, date and checksum are recorded under `source` in
[`src/corner_fiducials/data/templates.json`](../src/corner_fiducials/data/templates.json).
Use the checksum to establish that a local PDF is the same source before checking the
transcription. Do not replace the catalogue from a newer document without reviewing the
coordinate and scope changes.

Coordinates in that JSON file retain the reference's A/B/C/D names, original signs and
millimetre values. The reference illustration normally puts B/C above A/D, but the detector
allows rotated and mirrored images. Its A/B/C/D names do not mean array top-left, top-right,
bottom-right and bottom-left. Page numbers below count PDF pages including the cover;
printed page numbers are one lower.

## Eight unique coordinate tables, used by ten collection entries

| Reference pattern / API selector(s) | Collections using the table | v1.9 PDF pages | Scope and cautions |
|---|---|---|---|
| `iowa` | Iowa Growth | 4 | Almost rectangular: rotations/reflections can give nearly equal fits with different A/B/C/D names. |
| `mathews` | Mathews Growth | 4 | The source reports that Subject 001, Image 10 was incorrectly identified on the AAOF Legacy Collection website; this is a source-image identification note, not a detector result. |
| `forsyth_twin_original`, `fels`, `oregon` | Original pinpoint Forsyth Twin, Fels Longitudinal, remaining Oregon Growth subjects | 5–6 | Exactly identical four-point coordinates; one geometric pattern with three collection aliases. |
| `denver` | Denver Growth | 5–6 | The D row continues on page 6: D=(228.4, 7.3) mm. Some full-size images have no visible marks. |
| `michigan` | Michigan Growth | 6 | The source specifies the outer four corners when five marks per side are present. The detector warns; it does not certify outermost selection. |
| `oregon_optical` | Early optical Oregon subjects 015, 058, 133, 134, 183, 240, 242, 277, 295 | 6 | A wider circle/cross pattern, distinct from ordinary Oregon. Real optical localization remains unvalidated. |
| `burlington` | Burlington Growth | 7 | Some older deliveries were 223 dpi. Reference versions before v1.2 had incorrect coordinates. |
| `bolton_brush` | Bolton-Brush Growth | 7–8 | The punching template could be placed in reverse. Matching tries reflected placements. |

`get_templates()` retains ten source entries so existing collection selectors and provenance
remain available. Matching already groups the three exactly identical tables and evaluates
them once. A hypothesis for their shared pattern lists all selected aliases in
`template_types`; it is one pattern explanation, not three different detected devices.
Restricting `templates` to one alias restricts the returned aliases too; it supplies prior
knowledge rather than evidence that the image came from that collection.

## Similar shapes and limits of identification

The Iowa table is approximately rectangular. For example, its two long horizontal edges
are about 275 mm and its vertical edges about 222 mm; small deviations from a rectangle can
be comparable to pixel localization error. Reversing the letter assignment may therefore
fit almost as well. This is why a match can have ambiguous names even with a single table.
Other distinct tables, including Bolton-Brush and the shared Forsyth/Fels/Oregon pattern,
are also close enough to compete under image noise.

For Bolton-Brush, the reference's standard and reversed illustrations have a right-side
distance of about 159.6 mm and 152.5 mm, respectively. These are sides in those illustrated
placements; an arbitrary array's screen-right edge is not automatically C–D. The library
does not infer the skull's anatomical orientation.

The source gives no coordinate table for Richardson or a single consistent pattern for
the 90 Forsyth subjects added in 2018. No fixed pattern is invented for those cases.
`nominal_dpi` records source metadata, not an instruction to assume a particular pixel scale.
Resizing and unequal scanner scales can change the image geometry. A compatible pattern
and a fitted scale do not establish collection origin or anatomical calibration.
