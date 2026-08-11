#!/usr/bin/env python3
"""Rebuild or verify the public package manifest and SHA-256 checksums."""

from __future__ import annotations

import argparse
import hashlib
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "MANIFEST.tsv"
SUMS = ROOT / "SHA256SUMS.txt"
IGNORED_PARTS = {".git", ".pytest_cache", "__pycache__", "reproduced_figures"}


def public_files(*, include_manifest: bool) -> list[Path]:
    excluded_names = {"SHA256SUMS.txt"}
    if not include_manifest:
        excluded_names.add("MANIFEST.tsv")
    files = []
    for path in ROOT.rglob("*"):
        if not path.is_file():
            continue
        relative = path.relative_to(ROOT)
        if any(part in IGNORED_PARTS for part in relative.parts):
            continue
        if path.name in excluded_names or path.suffix == ".pyc":
            continue
        files.append(path)
    return sorted(files, key=lambda item: item.relative_to(ROOT).as_posix())


def canonical_bytes(path: Path) -> bytes:
    data = path.read_bytes()
    if path.suffix.lower() not in {".pdf", ".png"}:
        data = data.replace(b"\r\n", b"\n")
    return data


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    digest.update(canonical_bytes(path))
    return digest.hexdigest()


def manifest_text() -> str:
    rows = ["relative_path\tbytes\tsha256"]
    for path in public_files(include_manifest=False):
        relative = path.relative_to(ROOT).as_posix()
        rows.append(f"{relative}\t{len(canonical_bytes(path))}\t{sha256(path)}")
    return "\n".join(rows) + "\n"


def sums_text() -> str:
    rows = []
    for path in public_files(include_manifest=True):
        relative = path.relative_to(ROOT).as_posix()
        rows.append(f"{sha256(path)}  {relative}")
    return "\n".join(rows) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true", help="rebuild both files")
    mode.add_argument("--check", action="store_true", help="verify both files")
    args = parser.parse_args()

    if args.write:
        MANIFEST.write_text(manifest_text(), encoding="utf-8", newline="\n")
        SUMS.write_text(sums_text(), encoding="utf-8", newline="\n")
        print("CHECKSUMS_REBUILT")
        return 0

    expected_manifest = manifest_text()
    expected_sums = sums_text()
    manifest_ok = MANIFEST.read_text(encoding="utf-8-sig") == expected_manifest
    sums_ok = SUMS.read_text(encoding="utf-8-sig") == expected_sums
    print(f"MANIFEST_OK={manifest_ok}")
    print(f"SHA256SUMS_OK={sums_ok}")
    return 0 if manifest_ok and sums_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
