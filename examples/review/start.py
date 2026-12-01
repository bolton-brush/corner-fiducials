"""Prepare user-supplied images for the existing save-then-reveal review UI."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import json

import numpy as np
from PIL import Image
from corner_fiducials import __version__, detect, get_templates
from server import serve


def prepare(images, state, templates=None):
    """Create previews/predictions without changing source files or old observations."""
    images, state = images.resolve(), state.resolve()
    if not images.is_dir():
        raise ValueError('--images must be an existing folder')
    if images == state or images in state.parents or state in images.parents:
        raise ValueError('Image and state folders must be separate, not nested')
    ids = [t.id for t in get_templates(templates)]
    paths = sorted(p for p in images.iterdir() if p.is_file() and
                   p.suffix.lower() in {'.tif', '.tiff', '.png', '.jpg', '.jpeg', '.bmp'})
    if not paths:
        raise ValueError('No supported images in folder (subfolders are not scanned)')
    inventory = [{'path': str(p), 'sha256': sha256(p.read_bytes()).hexdigest()} for p in paths]
    session = {'library_version': __version__, 'templates': ids, 'sources': inventory}
    session_file = state / 'session.private.json'
    if session_file.exists():
        if json.loads(session_file.read_text()) != session:
            raise ValueError('Sources or settings changed; choose a new empty state folder')
        if not (state / 'manifest.private.json').exists():
            raise ValueError('Incomplete session; choose a new empty state folder')
        print('Reusing saved previews, predictions and observations.', flush=True)
        return
    if state.exists() and any(state.iterdir()):
        raise ValueError('Choose an empty state folder or an existing matching session')
    for name in ('images', 'predictions', 'annotations'):
        (state / name).mkdir(parents=True, exist_ok=True)
    rows = []
    for i, (path, source) in enumerate(zip(paths, inventory), 1):
        ident = f'{i:04d}'
        print(f'Preparing {i}/{len(paths)}: {path.name}', flush=True)
        with Image.open(path) as image:
            if getattr(image, 'n_frames', 1) != 1:
                raise ValueError(f'Multiframe images are not supported: {path.name}')
            # Preserve native grayscale bit depth. Convert color/palette inputs to L.
            pixels = np.asarray(image if image.mode in ('L', 'I', 'F') or
                                image.mode.startswith('I;16') else image.convert('L')).copy()
        result = detect(pixels, templates=ids)
        # Display-only percentile stretch; no resizing or EXIF rotation. Detector sees
        # original decoded pixels, and all UI coordinates remain native pixels.
        values = pixels.astype(float)
        lo, hi = np.percentile(values, [1, 99.7])
        if hi <= lo:
            lo, hi = values.min(), values.max()
        preview = (np.clip((values - lo) / (hi - lo) * 255, 0, 255).astype('uint8')
                   if hi > lo else np.zeros(values.shape, dtype='uint8'))
        Image.fromarray(preview).save(state / 'images' / f'{ident}.png')
        (state / 'predictions' / f'{ident}.json').write_text(json.dumps(result.to_dict(), indent=2))
        rows.append(dict(id=ident, filename=path.name, path=str(path),
                         source_sha256=source['sha256'], width=pixels.shape[1],
                         height=pixels.shape[0], sample_class='user_supplied'))
    (state / 'manifest.private.json').write_text(json.dumps(rows, indent=2))
    session_file.write_text(json.dumps(session, indent=2))


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--images', type=Path, required=True, help='Image folder (not recursive)')
    parser.add_argument('--state', type=Path, required=True, help='Separate local review output folder')
    parser.add_argument('--templates', nargs='+', help='Known template IDs; default: all')
    parser.add_argument('--port', type=int, default=8776)
    parser.add_argument('--prepare-only', action='store_true', help='Prepare files without starting server')
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error('--port must be 1..65535')
    try:
        prepare(args.images, args.state, args.templates)
    except (ValueError, OSError) as error:
        parser.exit(1, f'{error}\n')
    if not args.prepare_only:
        serve(args.state, args.port)


if __name__ == '__main__':
    main()
