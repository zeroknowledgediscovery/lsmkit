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

## Verify and publish

Run from this public checkout:

```bash
wheel=$(python -c 'import json; print(json.load(open("release-manifest.json"))["wheel"])')
python scripts/verify_wheel.py "wheels/$wheel" release-manifest.json --for-pypi --inspect-elf
python -m pip install --only-binary=:all: "wheels/$wheel"
python tests/smoke_notebook.py
```

Set up [Trusted Publishing](https://docs.pypi.org/trusted-publishers/) on TestPyPI
and PyPI for organization `zeroknowledgediscovery`, repository `lsmkit`,
workflow `publish.yml`, environments `testpypi` and `pypi`.

After pushing the desired wheel, start the manual **Publish verified wheel** action
and choose TestPyPI first:

```bash
gh workflow run publish.yml -f target=testpypi
```

The workflow automatically uses the committed wheel identified by release-manifest.json,
validates the archive and metadata, installs and tests it on Ubuntu 22.04/Python
3.10 and Ubuntu 24.04/Python 3.13, then uploads to the selected index. Publication never
occurs on an ordinary Git push. No GitHub Release is required. When ready, repeat
with `target=pypi` using the same commit/artifact. Never overwrite a published
version. The UKy license governs project-owned code; retain the applicable third-party
license and static-library source/relink materials.
