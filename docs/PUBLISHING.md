# Maintainer release workflow

Build the wheel on the private LSM repository's `dev-package` branch, not here. The public repository contains documentation and examples, not C++ source or a compiler toolchain.

1. Build and sync using the private repository's `scripts/build_portable_package.sh` and `scripts/sync_portable_release.py --wheel ... --out ... --public-checkout ../lsm-portable`. The build includes the static executables, Python wrappers, UKy LICENSE, third-party license texts, and embedded build provenance. The sync copies only LICENSE, release-manifest.json and docs/RELEASE.md into the public checkout. Review and commit/push these text files. Keep the staged wheel and manifest together. The current platform target is `py3-none-manylinux_2_35_x86_64`, not an ordinary `linux_x86_64` developer wheel.
2. Verify and test the exact artifact:
   ```bash
   python scripts/verify_wheel.py /path/to/candidate.whl /path/to/release-manifest.json --for-pypi --inspect-elf
   python -m pip install --only-binary=:all: /path/to/candidate.whl
   python tests/smoke_notebook.py
   ```
   Use a clean Python environment. The checks cover the archive hash, executable hashes, wheel/license metadata, platform tag and static ELF payloads. The notebook exercises training, inference, persistence, instability, qdistance and qsampling. The UKy license applies to project-owned code; keep required third-party notices and any applicable static-library source/relink materials available for redistribution.
3. Create a versioned GitHub Release tag at the public commit whose release-manifest.json records the exact wheel. Attach only the intended wheel and matching release-manifest.json; do not publish an sdist. A public release asset is itself binary distribution.
4. Configure [Trusted Publishing](https://docs.pypi.org/trusted-publishers/) for organization `zeroknowledgediscovery`, repository `lsm-portable`, workflow `publish.yml` and environments `testpypi` and `pypi`. Confirm the distribution name is available or owned by the project.
5. Run the manual **Publish verified wheel** workflow, choosing TestPyPI first. Supply the GitHub Release tag, expected wheel SHA256 and explicit publication confirmation. The workflow verifies the archive, checks Twine metadata, and tests wheel-only installs on Ubuntu 22.04/Python 3.10 and Ubuntu 24.04/Python 3.13 before publishing with OIDC. After validating the TestPyPI install, repeat for PyPI using the same archive. It never publishes on push.

The former RC1 core passed inference comparisons at 1e-12; RC2 retains the unpacked format. No package has been published yet. No Docker is required on the user's machine.
