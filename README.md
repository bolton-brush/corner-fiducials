# corner-fiducials

Find possible corner reference marks in a grayscale radiograph and compare their positions
with known AAOF punching patterns. The Python library takes an existing pixel array and
returns groups of four observed spots, possible A/B/C/D assignments, compatible template
IDs and warnings. A person must inspect the proposals before using them.

A **fiducial** is a reference mark on the film. Its known position in a punching template
can help establish image scale. This detector searches for bright/dark spots, then checks
whether four of them form a documented pattern. It uses image filters and geometric fits,
without a trained model or external service.

**Status: experimental proof of concept (`0.1.0a2`).** Synthetic/API tests and a small
real-image development pilot are available. Independent real-image accuracy, physical
A/B/C/D identification and measurement calibration have not been established.
See [validation evidence](docs/validation.md).

## Install and detect marks

From a repository checkout with Python 3.9 or later:

```sh
python -m pip install -e '.[dev,examples]'
```

The core API accepts NumPy arrays. File decoding is the caller's responsibility; this
example uses the optional Pillow dependency to open a single-frame grayscale image:

```python
import json
import numpy as np
from PIL import Image
from corner_fiducials import detect

with Image.open('radiograph.tif') as image:
    pixels = np.asarray(image).copy()  # image must already be grayscale
result = detect(pixels)
print(result.status)
print(json.dumps(result.to_dict(), indent=2))

for group in result.sets:
    print(group.review_priority, group.template_types, group.warnings)
    if group.named_points is not None:
        print(group.named_points['A'])
    else:
        print(group.best.fiducials, group.alternatives)  # tentative names
```

`detect` never changes the input array. Coordinates use its exact native pixels: zero-based
x rightward, y downward. A/B/C/D are the reference document's mark labels; rotation or
reflection can place them at different screen corners. A match can retain several name
or template explanations. No complete fit yields `status='not_found'` with the retained
spot candidates, rather than guessed missing coordinates.

If the pattern is known beforehand, restrict the search with
`detect(pixels, templates='bolton_brush')`. Scores and review priorities rank proposals;
they are not correctness probabilities. [The API reference](docs/api.md) defines every
public function, record, configuration field and warning.

## Review images in a browser

The existing development review interface is included in English:

```sh
python examples/review/start.py --images /path/to/images --state /path/to/review-state
```

Open the printed local address, mark visible groups, save, then reveal detector overlays
and competing explanations. Source images remain unchanged; observations and predictions
are stored in the separate state folder. See [review instructions](examples/review/README.md)
for supported image formats, controls and saved files.

## Supported patterns and main limitations

The catalogue preserves ten collection entries from AAOF *Scaled Measurements*, v1.9:
Iowa, Mathews, original Forsyth Twin, Fels, Denver, Michigan, early optical Oregon,
ordinary Oregon, Burlington and Bolton-Brush. They describe **eight unique coordinate
tables**. Original Forsyth/Fels/ordinary Oregon share one table, fitted once with three
collection aliases. Shape compatibility does not establish which collection supplied an
image. [Template sources](docs/templates.md) groups the entries and explains exceptions.

Matching allows arbitrary image rotation, reflection and one uniform scale factor.
It does not correct unequal axis scaling, shear or perspective distortion. Local searching
for a mark missed by whole-image extraction only searches A/D for a proposed B/C anchor
assignment. The four missing-candidate cases are tested and the limitation is documented.

Several returned groups may represent multiple punchings, competing letter assignments,
or false combinations involving text/anatomy. Inspect conflicts and alternative explanations;
do not count every proposal as a real punching. Search/output bounds can omit groups and
template explanations. [Known limitations](docs/uncertainty.md) explains how to interpret
those cases, including ambiguous names and provisional scale.

## Development and documentation

```sh
invoke test
invoke build
invoke check
```

Tests use synthetic data. Builds create a wheel and source archive; checks do not publish
them. `nix develop` supplies a locked development environment. See
[development instructions](docs/development.md) for setup, checks and optional publication.

| Location | Purpose |
|---|---|
| `src/corner_fiducials/` | Array API, spot extraction, matching and result records. |
| `src/corner_fiducials/data/templates.json` | Source coordinates, collection aliases and provenance. |
| `tests/` | Synthetic/API regression and review-workflow tests. |
| `examples/` | File adapter, synthetic example and local review interface. |
| [docs/](docs/README.md) | Method walkthrough, API, reference sources and validation evidence. |

No radiographs, human annotation exports, source inventories or credentials are bundled.

## Reference

The catalogue source is AAOF Legacy Collection, *Scaled Measurements from the AAOF Legacy
Collection Images*, v1.9 (2022-02-28). The
[official PDF download](https://www.aaoflegacycollection.org/AAOF_Images/AAOFScaledMeasurement.pdf)
now serves a newer version. [Template provenance](docs/templates.md) gives the historical
source checksum, retrieval guidance and page numbers.
