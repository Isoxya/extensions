# -*- coding: utf-8 -*-
"""Tests for the catalog scripts."""

import hashlib
import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts import add_extension, store  # noqa: E402


def make_extension(path, ext_id="example_tools", version="1.0.0"):
    path.parent.mkdir(parents=True, exist_ok=True)
    section = {
        "id": ext_id, "name": "Example Tools", "version": version,
        "author": "Tester", "description": "Example extension.",
        "actions": [{"id": "Ping", "title": "Ping", "summary": "Pings",
                     "subflow": "Ping"}],
    }
    project = {"schema_version": 1, "actions": [], "extension": section,
               "local_subflows": [{"name": "Ping", "actions": [],
                                   "variables": {}}]}
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("project.json", json.dumps(project))
        archive.writestr("manifest.json", "{}")
    return section


class StoreTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.index = {
            "schema": 1,
            "name": "Isoxya Extension Store",
            "repository": "https://github.com/Isoxya/isoxya-extensions.git",
            "branch": "main",
            "extensions": [],
        }
        self.source = self.root / "source.isy"
        make_extension(self.source)
        self.relative = "extensions/example_tools/example_tools-1.0.0.isy"
        self.target = self.root / self.relative
        self.target.parent.mkdir(parents=True)
        self.target.write_bytes(self.source.read_bytes())
        digest = hashlib.sha256(self.target.read_bytes()).hexdigest()
        self.index["extensions"] = [{
            "id": "example_tools", "name": "Example Tools",
            "version": "1.0.0", "file": self.relative,
            "sha256": digest, "size": self.target.stat().st_size,
        }]

    def tearDown(self):
        self.tmp.cleanup()

    def test_validate_accepts_good_entry(self):
        self.assertEqual(store.validate(self.root, self.index), [])

    def test_validate_rejects_bad_checksum(self):
        entry = self.index["extensions"][0]
        entry["sha256"] = "0" * 64
        errors = store.validate(self.root, self.index)
        self.assertTrue(any("sha256" in error for error in errors))

    def test_validate_rejects_duplicate_ids(self):
        self.index["extensions"].append(dict(self.index["extensions"][0]))
        errors = store.validate(self.root, self.index)
        self.assertTrue(any("duplicate" in error for error in errors))

    def test_validate_rejects_bad_id(self):
        self.index["extensions"][0]["id"] = "Bad-Id"
        errors = store.validate(self.root, self.index)
        self.assertTrue(any("valid extension id" in error for error in errors))

    def test_raw_url(self):
        url = store.raw_url(self.index, self.relative)
        self.assertEqual(
            url,
            "https://raw.githubusercontent.com/Isoxya/isoxya-extensions/"
            "main/" + self.relative)

    def test_add_extension_updates_index(self):
        saved = {}

        def fake_save(data, path=None):
            saved.update(data)

        with mock.patch.object(add_extension, "ROOT", self.root), \
                mock.patch.object(add_extension, "load_index",
                                  lambda: json.loads(json.dumps(self.index))), \
                mock.patch.object(add_extension, "save_index", fake_save):
            result = add_extension.main([str(self.source)])
        self.assertEqual(result, 0, "add_extension failed")
        self.assertEqual(len(saved["extensions"]), 1)
        entry = saved["extensions"][0]
        self.assertEqual(entry["id"], "example_tools")
        self.assertEqual(entry["version"], "1.0.0")
        self.assertEqual(entry["file"], "extensions/example_tools/"
                                        "example_tools-1.0.0.isy")
        self.assertEqual(len(entry["sha256"]), 64)


if __name__ == "__main__":
    unittest.main()
