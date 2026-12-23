#!/usr/bin/env python3
"""Prepare the active wheel from public VERSION and README.md, without rebuilding."""
import base64
import copy
import csv
from email.parser import BytesParser
import hashlib
import io
import json
from pathlib import Path
import re
import tempfile
import zipfile

from verify_wheel import verify

ROOT = Path(__file__).resolve().parents[1]
# Normalized release versions; optional release candidate for future testing.
VERSION_RE = r"(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)(?:(?:a|b|rc)(?:0|[1-9][0-9]*))?"


def digest(data):
    return "sha256=" + base64.urlsafe_b64encode(hashlib.sha256(data).digest()).rstrip(b"=").decode()


def replace_one(pattern, replacement, data, label):
    result, count = re.subn(pattern, replacement, data, flags=re.MULTILINE)
    if count != 1:
        raise ValueError(f"Expected one {label}, found {count}")
    return result


def read_record(z, path):
    rows = list(csv.reader(io.StringIO(z.read(path).decode("utf-8"))))
    if len(rows) != len(z.namelist()) or {row[0] for row in rows} != set(z.namelist()):
        raise ValueError("Invalid wheel RECORD entries")
    for name, checksum, size in rows:
        if name == path:
            if checksum or size:
                raise ValueError("RECORD must not hash itself")
        else:
            data = z.read(name)
            if checksum != digest(data) or size != str(len(data)):
                raise ValueError(f"Invalid RECORD hash or size: {name}")


def release_markdown(m):
    return (
        "# Release artifact\n\n"
        "Generated from the private LSM repository. The wheel is in wheels/. "
        "The public package version is controlled by VERSION.\n\n"
        f"- Package version: `{m['package_version']}`\n"
        f"- Runtime revision: `{m['runtime_commit']}`\n"
        f"- Wheel: `{m['wheel']}`\n"
        f"- Wheel SHA256: `{m['wheel_sha256']}`\n"
        f"- License expression: `{m['license_expression']}`\n"
        f"- License SHA256: `{m['license_sha256']}`\n"
        f"- Platform tags: `{', '.join(m['wheel_tags'])}`\n\n"
        "Install the wheel under wheels/ or see the publishing guide for PyPI.\n"
    )


def prepare(root=ROOT):
    version = (root / "VERSION").read_text().strip()
    if not re.fullmatch(VERSION_RE, version):
        raise ValueError("VERSION must be a normalized version such as 0.1.0 or 0.2.0rc1")
    description = ((root / "README.md").read_text(encoding="utf-8").rstrip() + "\n").encode("utf-8")
    if not description.strip():
        raise ValueError("README.md must not be empty")
    manifest_path = root / "release-manifest.json"
    m = json.loads(manifest_path.read_text())
    old = m["package_version"]
    tags, = m["wheel_tags"]
    expected = f"lsmkit-{old}-{tags}.whl"
    if not re.fullmatch(VERSION_RE, old) or m["wheel"] != expected:
        raise ValueError("Active wheel filename/version mismatch")
    source = root / "wheels" / expected
    verify(source, manifest_path, publish=True)
    old_prefix = f"lsmkit-{old}.dist-info/"
    new_prefix = f"lsmkit-{version}.dist-info/"
    record_name = old_prefix + "RECORD"
    new_record = new_prefix + "RECORD"
    new_name = f"lsmkit-{version}-{tags}.whl"
    target = source.with_name(new_name)

    with zipfile.ZipFile(source) as z:
        read_record(z, record_name)
        old_metadata = z.read(old_prefix + "METADATA")
        header, separator, body = old_metadata.partition(b"\n\n")
        if not separator:
            raise ValueError("Wheel METADATA has no description separator")
        fields = BytesParser().parsebytes(old_metadata)
        if fields["Version"] != old:
            raise ValueError("Wheel metadata version mismatch")
        if fields["Description-Content-Type"] != "text/markdown":
            raise ValueError("Expected Markdown long description in wheel METADATA")
        init = z.read("lsm/__init__.py")
        new_init = replace_one(
            rb'^__version__[ \t]*=[ \t]*["\']' + re.escape(old.encode()) + rb'["\'][ \t]*$',
            b'__version__ = "' + version.encode() + b'"',
            init, "lsm.__version__",
        )
        if version == old:
            if body.rstrip() != description.rstrip():
                raise ValueError("README.md changed: choose a new VERSION before publishing.")
            print(f"Version {version} already prepared: {source.name}")
            return source
        # Preserve the payload and file modes, changing only package version and description.
        with tempfile.TemporaryDirectory(prefix=".version-", dir=source.parent) as tmp:
            staged = Path(tmp) / new_name
            record = []
            with zipfile.ZipFile(staged, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as out:
                for info in z.infolist():
                    name = info.filename
                    if name == record_name:
                        continue
                    if name.endswith(("/RECORD.jws", "/RECORD.p7s")):
                        raise ValueError("Signed wheel cannot be re-versioned")
                    data = z.read(name)
                    new_info = copy.copy(info)
                    if name.startswith(old_prefix):
                        new_info.filename = new_prefix + name[len(old_prefix):]
                    if name == old_prefix + "METADATA":
                        data = replace_one(
                            rb"^Version: " + re.escape(old.encode()) + rb"$",
                            b"Version: " + version.encode(), header, "METADATA Version",
                        ) + b"\n\n" + description
                    elif name == "lsm/__init__.py":
                        data = new_init
                    out.writestr(new_info, data)
                    record.append((new_info.filename, digest(data), str(len(data))))
                record.append((new_record, "", ""))
                buf = io.StringIO(newline="")
                csv.writer(buf, lineterminator="\n").writerows(record)
                record_info = copy.copy(z.getinfo(record_name))
                record_info.filename = new_record
                out.writestr(record_info, buf.getvalue().encode())

            updated = dict(m, package_version=version, wheel=new_name,
                           wheel_sha256=hashlib.sha256(staged.read_bytes()).hexdigest())
            staged_manifest = Path(tmp) / "release-manifest.json"
            staged_manifest.write_text(json.dumps(updated, indent=2) + "\n")
            verify(staged, staged_manifest, publish=True)
            with zipfile.ZipFile(staged) as check:
                read_record(check, new_record)
            if target.exists() and target.read_bytes() != staged.read_bytes():
                raise FileExistsError(f"{target.name} already exists with different bytes. Choose a new VERSION.")
            staged.replace(target)
            staged_manifest.replace(manifest_path)
    (root / "docs/RELEASE.md").write_text(release_markdown(updated))
    source.unlink()
    print(f"Prepared {target.name}; original runtime and platform unchanged.")
    return target


if __name__ == "__main__":
    prepare()
