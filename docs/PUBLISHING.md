# Update and publish

## Update the public repository

Make and commit source changes in the private LSM repository on `dev-package`.
From that checkout run:

```bash
git -C ../lsmkit pull --ff-only
JOBS=12 python scripts/sync_portable_release.py
cd ../lsmkit
git status --short
git add wheels/ LICENSE release-manifest.json docs/RELEASE.md
git commit -m "Update LSMkit package"
git push
```

This copies the source-free `lsmkit` Linux wheel into `wheels/` and updates its metadata.
No C++ source is transferred, and no separate staging directory or automatic push
is used. After migrating from the old distribution, remove the obsolete `wheels/lsm_portable-*.whl` file before committing the new wheel. A Git commit makes
the wheel itself public.

## Publish with Twine

From the public checkout, using existing PyPI credentials:

```bash
./upload.sh
```

The script picks exactly the wheel named in release-manifest.json, verifies its
hash, executable metadata, package name and license, runs Twine's package check,
and uploads only that wheel. It does not rebuild, commit or upload an sdist.
Use `./upload.sh --check` to check without uploading or
`./upload.sh testpypi` for TestPyPI. You need Twine (a current release) and a
PyPI token with permission for LSMkit. Never put tokens in this repository or
reuse an already uploaded version's filename for changed bytes.

For local functional testing, install the wheel and execute the included example:

```bash
wheel=$(python -c 'import json; print(json.load(open("release-manifest.json"))["wheel"])')
python -m pip install --only-binary=:all: "wheels/$wheel"
python tests/smoke_notebook.py
```

The existing manual [GitHub Actions publishing workflow](../.github/workflows/publish.yml)
remains optional for Trusted Publishing users. It is not required for Twine.
The UKy license and applicable third-party license and static-library
source/relink materials remain part of the distribution requirements.
