# Developing and checking the library

This page is for contributors working from a repository checkout. The package provides an
array-only detector; optional examples decode files and run a local review UI outside the
core library. Python 3.9 or later is required. No image dataset is downloaded by installation.

## Set up and run tests

From the repository root, create an environment and install development/example dependencies:

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -e '.[dev,examples]'
invoke test
```

NumPy, headless OpenCV and SciPy are core dependencies. Pillow is used by file/UI examples.
`invoke test` runs synthetic/API regression tests. For the existing image review interface,
see [examples/review/README.md](../examples/review/README.md).

Alternatively, with Nix and its `nix-command` and `flakes` features enabled:

```sh
nix develop
invoke test
invoke build --no-isolation
```

If those features are disabled, enter with
`nix --extra-experimental-features 'nix-command flakes' develop` without changing global
settings. `flake.lock` pins the Nix input. The shell supplies Python, numerical dependencies
and build/test tools; it does not supply image data.

## Check a distribution

```sh
invoke build
invoke check
```

`invoke build` uses the PEP 517 build frontend to create a wheel and source archive in
`dist/`. `--no-isolation` uses dependencies already installed in the environment.
`invoke check` runs Twine metadata checks on those files; it does not upload them.
Also check that an installed wheel can import the package and load `get_templates()`.
The HTML review interface is included in the source archive and run from the checkout,
not imported by the library.

The GitHub test workflow runs on Ubuntu 24.04 with Python 3.9, 3.11, 3.12 and 3.13. Jobs run
independently. See [workflow results](https://github.com/bolton-brush/corner-fiducials/actions/workflows/tests.yml)
for executed runs. The first historical run failed while provisioning Python 3.9 on Ubuntu
26.04 before tests started; workflow configuration itself does not demonstrate a passing run.

## Maintain the public contract

When changing behavior, schemas, thresholds or template data, update the affected API
reference, docstrings, examples and tests. Keep coordinates in the exact caller-array axes;
do not add file/network access to the core API or mutate caller pixels. Document ambiguity,
conflicts and search bounds. Synthetic fixtures check behavior; performance claims require
independent real-image evidence as described in [validation.md](validation.md).

Do not commit local image folders, annotation exports, source inventories, credentials or
machine-specific paths. The example accepts user-supplied folders and writes review state
to a separate local directory.

## Optional future package publication

This proof of concept has not been published to a package index and has no release notes.
Publication commands are available for a maintainer's later explicit release decision:

```sh
invoke publish --repository testpypi
invoke publish --repository pypi
```

They require project ownership and configured credentials. The manual `publish-distribution`
workflow instead requires a matching GitHub environment and configured PyPI/TestPyPI Trusted
Publisher. Tests and ordinary pushes do not upload a package. Never put credentials in Git.
