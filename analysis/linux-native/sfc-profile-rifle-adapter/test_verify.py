#!/usr/bin/env python3
"""In-memory negative verification tests; never edit dependency files."""
import json
from pathlib import Path
import unittest
from unittest.mock import patch
import verify_components as v

ORIGINAL = Path.read_bytes
MANIFEST = v.HERE / "dependency_pins.json"

class Verification(unittest.TestCase):
    def replace(self, path, content):
        def read(candidate):
            return content if candidate == path else ORIGINAL(candidate)
        return patch.object(Path, "read_bytes", read)

    def rejected_manifest(self, transform):
        data = json.loads(ORIGINAL(MANIFEST))
        transform(data)
        with self.replace(MANIFEST, json.dumps(data).encode()):
            with self.assertRaises(ValueError):
                v.verify_components()

    def test_exact(self):
        self.assertEqual(v.verify_components(), v.sha(ORIGINAL(MANIFEST)))

    def test_every_dependency_mutation(self):
        data = json.loads(ORIGINAL(MANIFEST))
        for name in data["files"]:
            with self.subTest(name=name), self.replace(v.PUBLIC / name, b"modified"):
                with self.assertRaises(ValueError):
                    v.verify_components()

    def test_missing_new_production(self):
        for name in v.PRODUCTION:
            with self.subTest(name=name):
                self.rejected_manifest(lambda data: data["files"].pop(name))

    def test_changed_binding(self):
        self.rejected_manifest(lambda data: data["binding_sha256"].update(rules="0" * 64))

    def test_changed_source(self):
        self.rejected_manifest(lambda data: data["input_sha256"].update(SFC="0" * 64))

    def test_changed_integration(self):
        self.rejected_manifest(lambda data: data["integration"].update(card_native_connected=True))

    def test_unsafe_path(self):
        self.rejected_manifest(lambda data: data["files"].update({"../unexpected": "0" * 64}))

    def test_original_backend_preserved(self):
        old = (v.PUBLIC / "sfc-gundam-rifle-runtime/runtime_bridge.cpp").read_text()
        new = (v.HERE / "runtime_bridge.cpp").read_text()
        def body(text, start, end):
            return text[text.index(start):text.index(end)]
        self.assertEqual(body(old, "constexpr unsigned extra_native_ranges", "[[noreturn]]"),
                         body(new, "constexpr unsigned extra_native_ranges", "[[noreturn]]"))
        # Lifetime protection intentionally persists after terminal cleanup.
        old_backend = body(old, "void backend(", "r::Authority authority()")
        new_backend = body(new, "void backend(", "r::Authority authority()")
        self.assertEqual(old_backend.replace("if(active())", "if(ever_admitted)"), new_backend)

if __name__ == "__main__":
    unittest.main()
