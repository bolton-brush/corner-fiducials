# Local image review example

This is the existing development review interface, translated into English and connected
to a user-supplied image folder. It lets you mark visible fiducials before revealing the
library's proposed four-point groups. It is a development example, not a production viewer
or an independent accuracy study. No radiographs or saved human annotations are bundled.

## Start from the repository root

Install the package and optional file-decoding dependency, then start the example:

```sh
python -m pip install -e '.[examples]'
python examples/review/start.py --images /path/to/images --state /path/to/review-state
```

Use two separate, non-nested folders outside the repository. The image folder must exist;
the state folder must be empty/new on the first run. The script scans only the top level,
sorts filenames, prepares previews and predictions, and prints `http://127.0.0.1:8776/`.
Open that address in a browser. Preparing many large images can take time before the server
starts. Stop it with Ctrl-C.

Supported inputs are single-frame TIFF, PNG, JPEG and BMP. Native grayscale bit depth is
preserved for detection; color/palette images are converted to grayscale by Pillow. No EXIF
rotation or resizing is applied. A percentile contrast stretch affects only the displayed
preview, not detector pixels. Positions remain in the decoded array's native pixel axes.
Multi-frame files are rejected rather than silently selecting a frame.

If the pattern is already known, add `--templates bolton_brush` (or several catalogue IDs).
Use `--port 8777` if the default port is occupied. `--prepare-only` prepares local files
without starting the server. Rerunning the same command reuses saved predictions and
observations. Changed sources, template selections or library version require a new state
folder. After editing detector code without a version change, also choose a new state
folder: the example does not fingerprint implementation files.

## Review an image

1. Mark four visible spots per real group, in any order. Add another group for another
   punching. Choose partial, no confirmed marks or unjudgeable instead of guessing.
2. Scroll to zoom; right-drag or Space-drag to pan; drag a point to adjust it. Fit image
   restores the full view. Save your observation before revealing predictions.
3. Reveal predictions. Select a proposed group and its alternate letter/template explanations
   to view orange overlays. Colors on your own points distinguish observed groups.
4. Inspect warnings, name ambiguity and conflicts. The details panel uses one-based group
   numbers for conflicts, matching the selector. Preferred/alternative/fallback are review
   suggestions; none certifies a real group. An image with no returned group can still
   retain candidate evidence in its saved prediction JSON.
5. Optionally save feedback. Edits to observed groups/status after reveal are recorded;
   prior annotation revisions are preserved in `annotations/history.jsonl`.

The tool records unordered points, not verified physical A/B/C/D identity. Hiding predictions
until save does not establish that a reviewer has never seen the image or predictions before.

## Local files and scope

The state folder contains `images/` (PNG previews), `predictions/` (complete detector JSON),
`annotations/` (observations/history), `manifest.private.json` (source paths/checksums) and
`session.private.json` (input inventory/settings). They can contain identifying filenames,
local paths and annotation content. Keep this folder outside the repository. Source images
are never changed. The server listens only on the local loopback interface; it is not an
internet hosting service or a multi-user annotation platform.

The example retains the original canvas, annotation, revision and save/reveal workflow.
Folder preparation replaces the earlier fixed eight-image manifest and precomputed outputs.
Further UI cleanup remains follow-up issue #6. The core package imports no UI/server code.
