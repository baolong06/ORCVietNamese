"""Pack, verify and restore the complete local UIT-HWDB snapshot for Git LFS.

No dataset label is changed. Archives contain a per-file SHA-256 inventory;
the small dataset/manifest.json records the archive hashes and image counts.
"""
from __future__ import annotations

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path, PurePosixPath
import time
import zipfile


PARTS = ("UIT_HWDB_line", "UIT_HWDB_paragraph", "UIT_HWDB_word")
INVENTORY = "__snapshot__/manifest.json"
BLOCK = 1024 * 1024


def digest(path):
    checksum = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(BLOCK), b""):
            checksum.update(chunk)
    return checksum.hexdigest()


def snapshot_record(root, archive, name, entries):
    suffixes = Counter(PurePosixPath(entry["path"]).suffix.lower() for entry in entries)
    return {"name": name, "archive": archive.relative_to(root).as_posix(),
        "archive_bytes": archive.stat().st_size, "archive_sha256": digest(archive),
        "file_count": len(entries), "image_count": suffixes[".jpg"],
        "label_json_count": sum(PurePosixPath(item["path"]).name == "label.json" for item in entries),
        "uncompressed_bytes": sum(item["size"] for item in entries), "extension_counts": dict(suffixes)}


def read_source(path, folder, root):
    before = path.stat()
    if path.is_symlink() or not path.resolve().is_relative_to(folder.resolve()):
        raise ValueError(f"Link outside snapshot is not supported: {path}")
    data = path.read_bytes()
    after = path.stat()
    if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
        raise RuntimeError(f"Source changed during snapshot: {path}")
    return data, {"path":path.relative_to(root).as_posix(), "size":len(data),
                  "sha256":hashlib.sha256(data).hexdigest()}, before


def read_manifest(root):
    manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
    if manifest.get("version") != 1:
        raise ValueError("Unsupported dataset manifest")
    if {item["name"] for item in manifest["parts"]} != set(PARTS):
        raise ValueError("Dataset manifest must contain exactly the three expected corpora")
    for part in manifest["parts"]:
        if part["archive"] != f"archives/{part['name']}.zip":
            raise ValueError("Unexpected archive path")
    return manifest


def build(root, reuse_existing=False):
    archives = root / "archives"
    archives.mkdir(parents=True, exist_ok=True)
    snapshot = {"version": 1, "snapshot_date": "2026-11-05", "parts": [],
        "source": "https://github.com/hieunghia-pat/UIT-HWDB-dataset",
        "scope": "Complete local dataset folders, including images, current labels, original-label backups and audit artifacts.",
        "quality_note": "A byte-verified snapshot, not an exhaustive visual transcription audit. Known label issues remain documented."}
    for name in PARTS:
        folder = root / name
        if not folder.is_dir():
            raise FileNotFoundError(folder)
        archive = archives / f"{name}.zip"
        if archive.exists():
            if not reuse_existing:
                raise FileExistsError(f"Archive already exists: {archive}; preserve existing snapshots")
            with zipfile.ZipFile(archive) as existing:
                inventory = json.loads(existing.read(INVENTORY))
                if inventory["version"] != 1 or inventory["part"] != name:
                    raise ValueError("Existing archive identity mismatch")
                entries = inventory["files"]
            record = snapshot_record(root, archive, name, entries)
            archive_inventory(root, record)
            snapshot["parts"].append(record)
            print(json.dumps({"event":"archive_reused", **record}), flush=True)
            continue
        files = sorted(path for path in folder.rglob("*") if path.is_file())
        entries = []
        started = time.monotonic()
        pending = archive.with_suffix(".zip.pending")
        with ThreadPoolExecutor(max_workers=12) as readers, zipfile.ZipFile(
                pending, "x", compression=zipfile.ZIP_DEFLATED, compresslevel=1, allowZip64=True) as bundle:
            # Limit prefetch memory while reading tiny dataset files concurrently.
            for start in range(0, len(files), 128):
                futures = [readers.submit(read_source, path, folder, root) for path in files[start:start+128]]
                for offset, future in enumerate(futures):
                    data, entry, before = future.result()
                    info = zipfile.ZipInfo(entry["path"], time.localtime(before.st_mtime)[:6])
                    info.compress_type = zipfile.ZIP_DEFLATED
                    info._compresslevel = 1
                    bundle.writestr(info, data)
                    entries.append(entry)
                    index = start + offset + 1
                    if index % 5000 == 0 or index == len(files):
                        print(json.dumps({"event":"pack", "part":name, "files":index,
                            "total_files":len(files), "seconds":round(time.monotonic()-started,1)}), flush=True)
            bundle.writestr(INVENTORY, json.dumps({"version": 1, "part": name, "files": entries},
                ensure_ascii=False, separators=(",", ":")))
        pending.replace(archive)
        record = snapshot_record(root, archive, name, entries)
        snapshot["parts"].append(record)
        print(json.dumps({"event": "archive_ready", **record}), flush=True)
    snapshot["totals"] = {key: sum(item[key] for item in snapshot["parts"])
        for key in ("file_count", "image_count", "label_json_count", "archive_bytes", "uncompressed_bytes")}
    (root / "manifest.json").write_text(json.dumps(snapshot, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"event": "snapshot_ready", "totals": snapshot["totals"]}), flush=True)


def archive_inventory(root, part):
    path = root / part["archive"]
    with path.open("rb") as stream:
        if stream.read(64).startswith(b"version https://git-lfs.github.com/spec/v1"):
            raise ValueError(f"{path} is an LFS pointer; run git lfs pull first")
    if path.stat().st_size != part["archive_bytes"] or digest(path) != part["archive_sha256"]:
        raise ValueError(f"Archive size/SHA-256 mismatch: {path}")
    with zipfile.ZipFile(path) as bundle:
        inventory = json.loads(bundle.read(INVENTORY))
        entries = inventory["files"]
        if inventory.get("version") != 1 or inventory.get("part") != part["name"]:
            raise ValueError("Archive inventory version/part mismatch")
        names = [entry["path"] for entry in entries]
        archived = bundle.namelist()
        if len(entries) != part["file_count"] or len(names) != len(set(names)):
            raise ValueError("Invalid inventory count or duplicate paths")
        if len(archived) != len(set(archived)) or set(archived) != set(names) | {INVENTORY}:
            raise ValueError("Archive members differ from the inventory")
        for entry in entries:
            relative = PurePosixPath(entry["path"])
            if relative.is_absolute() or ".." in relative.parts or "\\" in entry["path"]:
                raise ValueError("Unsafe archive path")
            if relative.parts[0] != part["name"] or any(":" in p for p in relative.parts):
                raise ValueError("Unexpected archive target")
            if bundle.getinfo(entry["path"]).file_size != entry["size"]:
                raise ValueError("Member size differs from inventory")
    return path, entries


def verify(root):
    manifest = read_manifest(root)
    for part in manifest["parts"]:
        archive, entries = archive_inventory(root, part)
        with zipfile.ZipFile(archive) as bundle:
            for index, entry in enumerate(entries, 1):
                checksum = hashlib.sha256()
                with bundle.open(entry["path"]) as stream:
                    for chunk in iter(lambda: stream.read(BLOCK), b""):
                        checksum.update(chunk)
                if checksum.hexdigest() != entry["sha256"]:
                    raise ValueError(f"Member checksum mismatch: {entry['path']}")
                if index % 10000 == 0 or index == len(entries):
                    print(json.dumps({"event": "verify", "part": part["name"],
                        "verified_files": index, "total_files": len(entries)}), flush=True)
    print(json.dumps({"event": "verified", "totals": manifest["totals"]}), flush=True)


def extract(root, output):
    manifest = read_manifest(root)
    output = output.resolve()
    for part in manifest["parts"]:
        archive, entries = archive_inventory(root, part)
        destination = output / part["name"]
        if destination.exists():
            raise FileExistsError(f"Refusing to overwrite existing dataset: {destination}")
    output.mkdir(parents=True, exist_ok=True)
    for part in manifest["parts"]:
        archive, entries = archive_inventory(root, part)
        with zipfile.ZipFile(archive) as bundle:
            for index, entry in enumerate(entries, 1):
                target = output / entry["path"]
                if not target.resolve().is_relative_to(output):
                    raise ValueError("Extraction target outside output")
                target.parent.mkdir(parents=True, exist_ok=True)
                checksum = hashlib.sha256()
                with bundle.open(entry["path"]) as source, target.open("xb") as sink:
                    for chunk in iter(lambda: source.read(BLOCK), b""):
                        checksum.update(chunk)
                        sink.write(chunk)
                if target.stat().st_size != entry["size"] or checksum.hexdigest() != entry["sha256"]:
                    raise ValueError(f"Extracted member verification failed: {target}")
                if index % 10000 == 0 or index == len(entries):
                    print(json.dumps({"event": "extract", "part": part["name"], "files": index}), flush=True)
    print(json.dumps({"event": "restored", "output": str(output), "totals": manifest["totals"]}), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=["pack", "verify", "extract"])
    parser.add_argument("--root", type=Path, default=Path("dataset"))
    parser.add_argument("--output", type=Path, help="Extraction directory; defaults to --root")
    parser.add_argument("--reuse-existing", action="store_true", help="Keep existing archives during an interrupted pack; verify afterwards")
    args = parser.parse_args()
    if args.operation == "pack":
        build(args.root, args.reuse_existing)
    elif args.operation == "verify":
        verify(args.root)
    else:
        extract(args.root, args.output or args.root)


if __name__ == "__main__":
    main()
