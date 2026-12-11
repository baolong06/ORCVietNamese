import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
import zipfile

from dataset_archives import PARTS, archive_inventory, build, digest, extract, verify


class DatasetArchiveTests(unittest.TestCase):
    def create_snapshot(self, root):
        for name in PARTS:
            folder = root / name / name / "train_data" / "1"
            folder.mkdir(parents=True)
            (folder / "1.jpg").write_bytes(b"sample image bytes\x00\xff")
            (folder / "label.json").write_text('{"1.jpg":"chữ Việt"}', encoding="utf-8")
        with contextlib.redirect_stdout(io.StringIO()):
            build(root)

    def test_round_trip_verifies_every_byte_and_does_not_overwrite_existing_data(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "source"
            self.create_snapshot(root)
            output = Path(tmp) / "restored"
            with contextlib.redirect_stdout(io.StringIO()):
                verify(root)
                extract(root, output)
            for name in PARTS:
                for original in (root / name).rglob("*"):
                    if original.is_file():
                        self.assertEqual(original.read_bytes(), (output / original.relative_to(root)).read_bytes())
            with self.assertRaises(FileExistsError):
                extract(root, output)
            manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(manifest["totals"]["image_count"], 3)
            self.assertEqual(manifest["totals"]["file_count"], 6)

    def test_corrupt_archive_fails_before_extraction(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "source"
            self.create_snapshot(root)
            path = root / "archives" / f"{PARTS[0]}.zip"
            with path.open("ab") as stream:
                stream.write(b"corruption")
            output = Path(tmp) / "output"
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                extract(root, output)
            self.assertFalse(output.exists())

    def test_traversal_path_in_inventory_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "archives").mkdir()
            path = root / "archives" / f"{PARTS[0]}.zip"
            entry = {"path": "../escape.txt", "size": 1, "sha256": "irrelevant"}
            with zipfile.ZipFile(path, "w") as bundle:
                bundle.writestr(entry["path"], b"x")
                bundle.writestr("__snapshot__/manifest.json", json.dumps({"version": 1, "part": PARTS[0], "files": [entry]}))
            part = {"name": PARTS[0], "archive": f"archives/{PARTS[0]}.zip",
                    "archive_bytes": path.stat().st_size, "archive_sha256": digest(path), "file_count": 1}
            with self.assertRaisesRegex(ValueError, "Unsafe"):
                archive_inventory(root, part)

    def test_lfs_pointer_explains_how_to_retrieve_the_archive(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "archives").mkdir()
            path = root / "archives" / f"{PARTS[0]}.zip"
            path.write_text("version https://git-lfs.github.com/spec/v1\noid sha256:abc\nsize 1\n", encoding="utf-8")
            part = {"name": PARTS[0], "archive": f"archives/{PARTS[0]}.zip"}
            with self.assertRaisesRegex(ValueError, "git lfs pull"):
                archive_inventory(root, part)


if __name__ == "__main__":
    unittest.main()
