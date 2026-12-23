#!/usr/bin/env bash
# Upload the prebuilt wheel selected by release-manifest.json.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"

target="${1:-pypi}"
if [[ $# -gt 1 || "$target" != pypi && "$target" != testpypi && "$target" != --check ]]; then
    echo "Usage: $0 [pypi|testpypi|--check]" >&2
    exit 2
fi

PYTHON="${PYTHON:-python3}"
command -v twine >/dev/null || {
    echo "Install or upgrade Twine: $PYTHON -m pip install -U twine" >&2
    exit 1
}

"$PYTHON" scripts/prepare_release.py

WHEEL=$("$PYTHON" - <<'PYTHON_CODE'
import json
from pathlib import Path
name = json.loads(Path("release-manifest.json").read_text())["wheel"]
if name != Path(name).name or not name.startswith("lsmkit-") or not name.endswith(".whl"):
    raise SystemExit("Invalid LSMkit wheel filename in release-manifest.json")
wheel = Path("wheels") / name
if not wheel.is_file():
    raise SystemExit(f"Wheel not found: {wheel}")
print(wheel)
PYTHON_CODE
)
"$PYTHON" scripts/verify_wheel.py "$WHEEL" release-manifest.json --for-pypi
twine check "$WHEEL"

if [[ "$target" == --check ]]; then
    echo "Verification complete. Nothing uploaded."
    exit 0
fi
twine upload --repository "$target" "$WHEEL"
