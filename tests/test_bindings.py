"""Invented mappings only. No SCES report, review receipt or trust decision."""
from copy import deepcopy
import unittest
from io import BytesIO
from zipfile import ZipFile

from commons_engine import parse
from tools.bindings import check_mapping, fingerprint, impact, inventory
from tools.build import build


class MappingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with ZipFile(BytesIO(build())) as archive:
            cls.fixture = parse(archive.read("knowledge.json"))

    def setUp(self):
        # Stand-ins for the selection interface, never exported.
        self.doc = deepcopy(self.fixture)
        self.selected = set()
        for i, ref in enumerate(self.doc["evidence"].values()):
            if ref["status"] == "policy":
                continue
            key = f"fixture-{i}"
            self.selected.add((key, 1))
            ref.update(status="supported", locator="sces:claim/" + key, revision="1")
        self.review = inventory(self.doc)
        self.pin = fingerprint(self.review)

    def check(self):
        check_mapping(self.doc, self.review, expected_sha256=self.pin, selected=self.selected)

    def test_unselected_and_stale(self):
        self.check()
        self.selected.remove(("fixture-0", 1))
        self.selected.add(("fixture-0", 2))
        with self.assertRaisesRegex(ValueError, "unselected"):
            self.check()

    def test_material_drift_and_rewritten_map(self):
        row = next(r for r in self.doc["records"] if r["links"])
        for target, field in [(row, "label"), (row["links"][0], "relation"),
                              (row["facts"]["output"], "value"),
                              (self.doc["rules"]["operations"]["complete"], "explanation")]:
            original = target[field]
            target[field] = "changed"
            with self.assertRaisesRegex(ValueError, "mapping changed"):
                self.check()
            target[field] = original
        row["aliases"].append("new alias")
        self.review = inventory(self.doc)
        with self.assertRaisesRegex(ValueError, "mapping changed"):
            self.check()

    def test_withdrawal(self):
        ref = self.doc["evidence"][self.doc["records"][0]["id"]]
        affected = impact(self.review, ref["locator"], "1")
        self.assertIn(["records", self.doc["records"][0]["id"], "label"], affected["direct"])
        self.assertEqual(affected["retest"], sorted(self.doc["rules"]["operations"]))
        with self.assertRaises(ValueError):
            impact(self.review, ref["locator"], "2")
        ref["status"] = "withdrawn"
        self.review = inventory(self.doc)
        self.pin = fingerprint(self.review)
        with self.assertRaisesRegex(ValueError, "unsupported"):
            self.check()

    def test_missing_proof_cannot_be_defaulted(self):
        self.doc["records"][0]["facts"]["missingProof"]["value"] = True
        self.review = inventory(self.doc)
        self.pin = fingerprint(self.review)
        with self.assertRaisesRegex(ValueError, "must remain unknown"):
            self.check()

    def test_fixture_cannot_qualify(self):
        mapping = inventory(self.fixture)
        with self.assertRaises(ValueError):
            check_mapping(self.fixture, mapping, expected_sha256=fingerprint(mapping), selected=set())
