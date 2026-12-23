"""Verify a prebuilt LSM wheel without rebuilding or changing its metadata."""
import argparse
from email.parser import BytesParser
import hashlib
import json
import re
from pathlib import Path, PurePosixPath
import subprocess
import tempfile
import zipfile


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def verify(wheel, manifest, *, publish=False, inspect_elf=False):
    meta = json.loads(manifest.read_text())
    require(wheel.name == meta["wheel"], "Wrong wheel filename")
    require(sha(wheel.read_bytes()) == meta["wheel_sha256"], "Wheel hash mismatch")
    with zipfile.ZipFile(wheel) as z:
        require(z.testzip() is None, "Corrupt wheel member")
        files = z.namelist()
        require(len(files) == len(set(files)), "Duplicate wheel members")
        require(all(not PurePosixPath(p).is_absolute() and ".." not in PurePosixPath(p).parts for p in files), "Unsafe archive path")
        require(not any(p.endswith((".c",".cc",".cpp",".cxx",".h",".hpp",".so",".a",".pyd")) for p in files), "Unexpected native source or extension")
        for p in ("lsm/__init__.py", "lsm/_api.py", "lsm/_runtime.py",
                  "predict_distribution.py", "qdistance.py", "qsample.py", "qsample_batch.py",
                  "lsm/_bin/build_info.json", "lsm/_bin/LSM", "lsm/_bin/lsm_infer"):
            require(p in files, f"Missing required member: {p}")
        info = json.loads(z.read("lsm/_bin/build_info.json"))
        require(info == meta["build_info"], "Build metadata differs from manifest")
        require(info["commit"] == meta["runtime_commit"], "Runtime revision mismatch")
        require(info["os"] == "Linux" and info["architecture"] == "x86_64", "Unexpected platform")
        require(info["model_format"] == "unpacked" and info["protocol"] == 1, "Unexpected model/protocol")
        for name in ("LSM","lsm_infer"):
            member = f"lsm/_bin/{name}"
            data = z.read(member)
            require(sha(data) == info["sha256"][name], f"Executable hash mismatch: {name}")
            require(data[:4] == b"\x7fELF" and ((z.getinfo(member).external_attr >> 16) & 0o111), f"Not executable ELF: {name}")
            if inspect_elf:
                with tempfile.TemporaryDirectory() as work:
                    f = Path(work) / name
                    f.write_bytes(data)
                    header = subprocess.check_output(["readelf","-h",str(f)], text=True)
                    program = subprocess.check_output(["readelf","-l",str(f)], text=True)
                    dynamic = subprocess.check_output(["readelf","-d",str(f)], text=True)
                    require("Advanced Micro Devices X86-64" in header, f"Wrong ELF CPU: {name}")
                    require("Requesting program interpreter" not in program and "(NEEDED)" not in dynamic, f"Dynamic dependencies: {name}")
                    notes = subprocess.check_output(["readelf","-n",str(f)], text=True)
                    require(not re.search(r"x86 ISA needed:.*x86-64-v[234]", notes), f"Non-baseline ISA: {name}")
        metadata, = [p for p in files if p.endswith(".dist-info/METADATA")]
        wheel_metadata, = [p for p in files if p.endswith(".dist-info/WHEEL")]
        msg = BytesParser().parsebytes(z.read(metadata))
        require(msg["Name"].lower().replace("_","-") == "lsm-portable", "Unexpected distribution")
        license_expr = msg.get("License-Expression") or msg.get("License") or "unspecified"
        tags = BytesParser().parsebytes(z.read(wheel_metadata)).get_all("Tag", [])
        require(tags and all(t.startswith("py3-none-") and t.endswith("x86_64") for t in tags), "Unexpected wheel tags")
        require(len(tags) == 1 and wheel.name.endswith("-" + tags[0] + ".whl"), "Wheel filename and internal tag differ")
        if publish:
            # Release policy: require an independently validated public Linux
            # portability tag; never rename a local Linux wheel to pass this.
            require(tags == ["py3-none-manylinux_2_35_x86_64"] and tags == meta.get("wheel_tags"), "Public release requires the manylinux_2_35_x86_64 tag")
            require(msg["Version"] == meta.get("package_version"), "Package version differs from manifest")
            require("LicenseRef-UKY-NonCommercial" in re.findall(r"[A-Za-z0-9][A-Za-z0-9.-]*", license_expr), "Unexpected project license for UKy public release")
            require(meta.get("license_expression") == license_expr, "Wheel license expression differs from synced manifest")
            license_files = msg.get_all("License-File", [])
            require(license_files == meta.get("license_files") and "LICENSE" in license_files, "Wheel license files differ from synced manifest")
            prefix = metadata.rsplit("/", 1)[0] + "/licenses/"
            canonical = (Path(__file__).resolve().parents[1] / "LICENSE").read_bytes()
            require(z.read(prefix + "LICENSE") == canonical and sha(canonical) == meta.get("license_sha256"), "Wheel/manifest/public LICENSE differ")
            notices = [p for p in license_files if p.startswith("THIRD_PARTY_NOTICES/")]
            require("THIRD_PARTY_NOTICES/NOTICE.txt" in notices, "Third-party notices missing")
            require(all(prefix + p in files for p in notices), "Declared third-party notices missing")
        print(json.dumps({"filename":wheel.name,"sha256":meta["wheel_sha256"],"runtime":info["commit"],
                          "version":msg["Version"],"license":license_expr,"tags":tags,"publish_gate":publish}, indent=2))

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("wheel", type=Path)
    p.add_argument("manifest", type=Path)
    p.add_argument("--for-pypi", action="store_true")
    p.add_argument("--inspect-elf", action="store_true")
    args = p.parse_args()
    verify(args.wheel, args.manifest, publish=args.for_pypi, inspect_elf=args.inspect_elf)

if __name__ == "__main__":
    main()
