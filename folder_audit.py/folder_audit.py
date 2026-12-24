#!/usr/bin/env python3
"""Create a read-only inventory of large, duplicate, and old files."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def scan(root: Path, top: int, older_days: int) -> dict:
    now = datetime.now(timezone.utc)
    cutoff = now.timestamp() - older_days * 86400
    files = []
    errors = []
    for current, dirs, names in os.walk(root, followlinks=False):
        dirs[:] = [name for name in dirs if not (Path(current) / name).is_symlink()]
        for name in names:
            path = Path(current) / name
            try:
                if path.is_symlink() or not path.is_file():
                    continue
                stat = path.stat()
                files.append({"path": str(path), "size_bytes": stat.st_size,
                              "modified_utc": datetime.fromtimestamp(stat.st_mtime, timezone.utc).isoformat(),
                              "mtime": stat.st_mtime})
            except OSError as exc:
                errors.append({"path": str(path), "error": str(exc)})

    by_size = defaultdict(list)
    for item in files:
        if item["size_bytes"]:
            by_size[item["size_bytes"]].append(item)
    duplicates = []
    for same_size in by_size.values():
        if len(same_size) < 2:
            continue
        by_hash = defaultdict(list)
        for item in same_size:
            try:
                by_hash[sha256_file(Path(item["path"]))].append(item["path"])
            except OSError as exc:
                errors.append({"path": item["path"], "error": str(exc)})
        for digest, paths in by_hash.items():
            if len(paths) > 1:
                duplicates.append({"sha256": digest, "size_bytes": same_size[0]["size_bytes"], "paths": sorted(paths)})

    largest = sorted(files, key=lambda item: (-item["size_bytes"], item["path"]))[:top]
    old = sorted((item for item in files if item["mtime"] < cutoff), key=lambda item: item["mtime"])
    for group in largest:
        group.pop("mtime", None)
    for item in old:
        item.pop("mtime", None)
    return {"root": str(root), "generated_utc": now.isoformat(), "file_count": len(files),
            "total_size_bytes": sum(item["size_bytes"] for item in files), "largest_files": largest,
            "duplicates": duplicates, "older_than_days": older_days, "old_files": old, "errors": errors}


def main() -> int:
    parser = argparse.ArgumentParser(description="Inventory large, duplicate, and old files without changing them.")
    parser.add_argument("folder", type=Path, help="Folder to scan")
    parser.add_argument("--top", type=int, default=20, help="Number of largest files to include (default: 20)")
    parser.add_argument("--older-than", type=int, default=365, metavar="DAYS", help="List files older than this many days (default: 365)")
    parser.add_argument("--output", type=Path, default=Path("folder-audit-report.json"), help="Report path (default: folder-audit-report.json)")
    args = parser.parse_args()
    root = args.folder.expanduser().resolve()
    if not root.is_dir():
        parser.error(f"not a folder: {root}")
    if args.top < 0 or args.older_than < 0:
        parser.error("--top and --older-than must be zero or greater")
    report = scan(root, args.top, args.older_than)
    destination = args.output.expanduser().resolve()
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Scanned {report['file_count']} files ({report['total_size_bytes']:,} bytes)")
    print(f"Found {len(report['duplicates'])} duplicate groups and {len(report['old_files'])} old files")
    print(f"Report: {destination}")
    if report["errors"]:
        print(f"Could not read {len(report['errors'])} entries; see report.errors")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
