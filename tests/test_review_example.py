"""Exercise the folder-driven adapter and original save/reveal/revision workflow."""
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from http.server import ThreadingHTTPServer
from threading import Thread
import json
import os
import subprocess
import sys
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import numpy as np
import pytest

Image = pytest.importorskip('PIL.Image')
REVIEW = Path(__file__).resolve().parents[1] / 'examples' / 'review'


def prepare(images, state):
    env = dict(os.environ, PYTHONPATH=str(REVIEW.parents[1] / 'src'))
    return subprocess.run([sys.executable, str(REVIEW / 'start.py'), '--images',
                           str(images), '--state', str(state), '--prepare-only',
                           '--templates', 'bolton_brush'], env=env,
                          capture_output=True, text=True)


def test_review_folder_save_reveal_and_revision_history(tmp_path):
    images, state = tmp_path / 'input', tmp_path / 'state'
    images.mkdir()
    pixels = np.zeros((100, 120), dtype=np.uint16)
    Image.fromarray(pixels).save(images / 'scan.tif')
    original = (images / 'scan.tif').read_bytes()
    assert prepare(images, state).returncode == 0
    assert (images / 'scan.tif').read_bytes() == original
    assert Image.open(state / 'images' / '0001.png').size == (120, 100)
    assert json.loads((state / 'predictions' / '0001.json').read_text())['status'] == 'not_found'

    spec = spec_from_file_location('review_example_server', REVIEW / 'server.py')
    server = module_from_spec(spec)
    spec.loader.exec_module(server)
    server.ROOT = state
    httpd = ThreadingHTTPServer(('127.0.0.1', 0), server.Handler)
    server.PORT = httpd.server_port
    thread = Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    base = f'http://127.0.0.1:{httpd.server_port}'

    def request(path, body=None, origin=None):
        headers = {'Content-Type': 'application/json'}
        if origin:
            headers['Origin'] = origin
        req = Request(base + path, data=json.dumps(body).encode() if body is not None else None,
                      headers=headers)
        try:
            with urlopen(req) as response:
                return response.status, response.read()
        except HTTPError as error:
            return error.code, error.read()

    try:
        code, html = request('/')
        assert code == 200 and b'<html lang="en">' in html
        code, data = request('/api/items')
        row = json.loads(data)[0]
        assert row['id'] == '0001' and 'path' not in row and 'source_sha256' not in row
        assert request('/api/prediction/0001')[0] == 403
        assert request('/images/0001.png')[0] == 200
        assert request('/images/../manifest.private.json')[0] == 404
        body = dict(id='0001', groups=[], observation='none', notes='', revision=0)
        assert request('/api/save', body, 'http://example.com')[0] == 403
        code, data = request('/api/save', body, base)
        assert code == 200 and json.loads(data)['revision'] == 1
        assert request('/api/prediction/0001')[0] == 200
        assert request('/api/save', body)[0] == 409  # stale tab
        body.update(revision=1, observation='partial', groups=[[[20, 30]]])
        code, data = request('/api/save', body)
        saved = json.loads(data)
        assert code == 200 and saved['reference_edited_after_reveal']
        assert saved['first_revealed_at'] and not saved['physical_names_verified']
        assert (state / 'annotations' / 'history.jsonl').exists()
    finally:
        httpd.shutdown()
        httpd.server_close()
        thread.join()
    assert prepare(images, state).returncode == 0  # observations survive a restart
    Image.fromarray(np.ones((100, 120), dtype=np.uint16)).save(images / 'scan.tif')
    failed = prepare(images, state)
    assert failed.returncode != 0 and 'Sources or settings changed' in failed.stderr
    assert json.loads((state / 'annotations' / '0001.json').read_text())['revision'] == 2


def test_review_rejects_multiframe_input(tmp_path):
    images = tmp_path / 'input'
    images.mkdir()
    frame = Image.fromarray(np.zeros((30, 30), dtype=np.uint8))
    frame.save(images / 'stack.tif', save_all=True, append_images=[frame])
    result = prepare(images, tmp_path / 'state')
    assert result.returncode != 0 and 'Multiframe images' in result.stderr
