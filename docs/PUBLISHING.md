# Update and publish

## Update the PyPI description

Edit the public `README.md` for the project description that will appear on PyPI.
For a description-only release, set a new `VERSION` and run `./upload.sh --check`.
The release script embeds the Markdown description in the wheel metadata without
recompiling or changing the native runtime. Then commit and push the prepared
wheel and metadata and run `./upload.sh` to publish. Published versions must not be rewritten.
Use ordinary Markdown, absolute documentation links and readable equations; the
README must work both on GitHub and on PyPI.

## Set the public release version

`VERSION` is the public package version. Edit it for each new release (for example,
`0.1.1` after `0.1.0`). The first stable release is `0.1.0`.
Do not reuse a published version for new content. Uploads never automatically
increment VERSION, so retrying a failed upload uses the same version and bytes.

`python scripts/prepare_release.py` prepares the selected wheel without Twine.
It updates the wheel filename, internal package and Python version metadata,
PyPI long description from README.md, RECORD hashes, release manifest and release notes. The C++ binaries, runtime
revision, platform tag and license remain unchanged. The previous active wheel
is replaced locally; no Git operation or network upload is performed.

## Update the public repository

Make and commit source changes in the private LSM repository on `dev-package`.
From that checkout run:

```bash
git -C ../lsmkit pull --ff-only
JOBS=12 python scripts/sync_portable_release.py
cd ../lsmkit
printf '0.1.2\n' > VERSION  # example: choose a new, unpublished version
./upload.sh --check
git status --short
git add -A VERSION README.md wheels/ LICENSE release-manifest.json docs/RELEASE.md
git commit -m "Update LSMkit package"
git push
```

This copies the source-free `lsmkit` Linux wheel into `wheels/` and updates its metadata.
No C++ source is transferred, and no separate staging directory or automatic push
is used. Older wheels may be removed from `wheels/` if no longer needed; the manifest
selects only the current artifact. A Git commit makes the wheel itself public.

## Publish with Twine

From the public checkout, using existing PyPI credentials:

```bash
./upload.sh
```

The script first prepares the desired version from VERSION (no recompilation),
then picks exactly the wheel named in release-manifest.json and verifies its
hash, executable metadata, package name and license, runs Twine's package check,
and uploads only that wheel. It does not rebuild, commit or upload an sdist.
Use `./upload.sh --check` to prepare/check without uploading, then review and
commit the changed VERSION, README.md, wheel, manifest and release notes before publication.
Use `./upload.sh testpypi` for TestPyPI. You need Twine (a current release) and a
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
