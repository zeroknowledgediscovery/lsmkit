# Maintainer release workflow

This is a distribution repository, not a C++ build repository. The original code and wheel-building script remain in the development repository. The wheel contains the already validated pure-Python modules and static executables, embedded build_info.json, matching package metadata and applicable license files. Do not rebuild in this repository, publish an sdist, substitute a dummy wheel, or copy the C++ source here.

## Release gates

1. Confirm licensing and rights to distribute the compiled package publicly. The repository's University of Kentucky non-commercial LICENSE was copied from the lab's NERO repository for its public examples/docs/tooling. The frozen RC1 wheel's metadata declares GPL-3.0-or-later; the private RC2 project metadata now uses LicenseRef-UKY-NonCommercial per the maintainer. The RC2 candidate must be newly built and verified. This public repository license does not relicense any earlier wheel. Confirm ownership, contributor rights, third-party runtime notices, and applicable corresponding-source obligations before any release. If a new package license or version is approved, change metadata and license in the private build repository, rebuild a new candidate and rerun tests; do not edit a verified wheel or strip notices. See [GPLv3 section 6](https://www.gnu.org/licenses/gpl-3.0.html#section6).
2. Preserve the tested wheel and manifest from the development handoff; use the exact file for validation. The release manifest records the archive hash, runtime SHA and two binary hashes, and must match its embedded build_info.json. See release-manifest.example.json, which contains placeholders and is not an approved manifest. The original runtime passed Ubuntu 22.04/Python 3.10 and Ubuntu 24.04/Python 3.13 CI.
3. Confirm intended platform and package name. The current direct-install RC is tagged py3-none-linux_x86_64. A public release uses an independently validated manylinux x86_64 platform tag; do not just rename the current archive or treat static linking as proof of every Linux system's compatibility. See [platform compatibility tags](https://packaging.python.org/en/latest/specifications/platform-compatibility-tags/). Confirm the actual release artifact in clean environments. No Docker is required on consumer machines.
4. Run locally:
   ```bash
   python scripts/verify_wheel.py /path/to/candidate.whl /path/to/release-manifest.json --inspect-elf
   python -m pip install --only-binary=:all: /path/to/candidate.whl
   python tests/smoke_notebook.py
   ```
   Use a clean Python environment without the old bindings. For the public artifact, add --for-pypi to the verifier and record explicit approval in the real manifest:
   ```json
   {
     "distribution_approval": {
       "approved": true,
       "license_review": "record the approved terms and corresponding-source/notice plan",
       "platform_review": "record the validated wheel tag and target-system test record"
     }
   }
   ```
   This is a maintainer sign-off, not an automatic legal or platform certification.
5. When licensing and platform reviews are complete, run the private development repository's scripts/sync_portable_release.py with the approved wheel, --license-review, --platform-review, and --public-checkout pointing to a clean clone of this repository. It stages the exact wheel outside Git and synchronizes only LICENSE, release-manifest.json and docs/RELEASE.md. Review and commit/push that text metadata; create a versioned GitHub Release tag at the reviewed public commit and attach only the approved wheel and matching release-manifest.json. The publishing workflow checks out that tag and requires its committed manifest to match the release asset byte-for-byte. The embedded license text/expression and third-party notices are checked too; a REVIEW_PENDING.md marker blocks publication. A public release asset is itself distribution; don't attach any unapproved binary even as a prerelease. Do not put the dataset in the Python wheel; examples remain in this repository.
6. Configure TestPyPI and PyPI **Trusted Publishers** for organization zeroknowledgediscovery, repo lsm-portable, workflow publish.yml, GitHub environments testpypi and pypi, respectively. Enable environment approval requirements if available. Confirm name availability or ownership separately. Consult [PyPI's Trusted Publishing guide](https://docs.pypi.org/trusted-publishers/).
7. Run the manual Publish verified wheel workflow, first targeting TestPyPI. It downloads the explicitly selected GitHub Release assets, checks their manifest/embedded binary properties, runs Twine metadata checks, installs and executes the example on Ubuntu 22.04/Python 3.10 and Ubuntu 24.04/Python 3.13, then publishes using OIDC. It never uploads on a normal push. After verifying TestPyPI install, repeat selecting PyPI with the same archive SHA. Do not overwrite or reuse a published version with different content.

## Status

The first GSS example was tested with the **CI-built wheel at runtime revision 4695bbb**, not an independently certified public manylinux wheel and not the byte-identical lightsabr artifact. That test trained 1,512 observations, held out 100, evaluated seven fields and passed all modern and compatible Python operations in the notebook. No public release assets, no PyPI credentials and no actual PyPI publication were created during repository initialization.
