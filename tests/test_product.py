"""Release controls using the selected records and isolated adverse mutations."""
from copy import deepcopy
import json
import unittest

from commons_engine import Approval, DataError, Engine, UnsupportedOperation, digest, encode
from tools.bindings import check_mapping, impact
from tools.production import compile_product, read, ROOT


class ReleaseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = read("knowledge/knowledge.json")
        cls.engine = Engine.open(ROOT / "knowledge")
        cls.cases = read("knowledge/cases.json")

    def test_conformance(self):
        self.assertEqual(encode(compile_product()), encode(self.doc))
        reverse = deepcopy(self.doc)
        reverse["records"].reverse()
        alternate = Engine(reverse)
        for case in self.cases:
            name, args = case["operation"], case["inputs"]
            result = self.engine.run(name, **args)
            self.assertEqual(result["value"], alternate.run(name, **args)["value"])
            self.assertEqual(result["status"], case["expect"]["status"])
            self.assertEqual(result["explanation"], self.doc["rules"]["operations"][name]["explanation"])
            self.assertTrue(result["trace"][0]["evidence"])
            if name == "select":
                self.assertFalse(result["unknown"])
            expect = case["expect"]
            if "sha256" in expect:
                self.assertEqual(digest(encode(result["value"])), expect["sha256"])
            else:
                self.assertEqual(result["value"], expect["value"])

    def test_reader_errors(self):
        with self.assertRaises(DataError):
            self.engine.run("inspect", id="review")
        with self.assertRaises(DataError):
            self.engine.run("assess", id="verify value", proved=[], failed=[])
        with self.assertRaises(DataError):
            self.engine.run("complete", id="review", proved=1, failed=[])
        with self.assertRaises(UnsupportedOperation):
            self.engine.run("approve")
        with self.assertRaises(UnsupportedOperation):
            Engine(dict(self.doc, contract="software-commons/2.0"))
        with self.assertRaises(DataError):
            Engine(dict(self.doc, edition="2.0.0"), sha256=digest(encode(self.doc)))

    def test_invoice(self):
        lookup = self.engine.run("select", result="receipt match recorded", object="invoice")
        key, = lookup["value"]["matched"]
        methods = self.engine.run("alternatives", id=key)["value"]
        by_label = {m["label"]: m["link"]["id"] for m in methods}
        diff = self.engine.run("compare", left=by_label["Manual receipt selection"],
                               right=by_label["Assisted receipt suggestion and confirmation"])["value"]
        self.assertTrue(diff["criteria"]["equal"])
        self.assertFalse(self.engine.run("compare", left=key, right="approve invoice")["value"]["criteria"]["equal"])
        proof = ["receipt available", "within applicable tolerance", "match executed"]
        for proved, failed, expected in [(proof[1:], [], None), (proof[:1], [proof[1]], False),
                                          (proof, [], True)]:
            self.assertIs(self.engine.run("complete", id=key, proved=proved, failed=failed)["value"], expected)
        self.assertIsNone(self.engine.run("complete", id="approve invoice", proved=proof, failed=[])["value"])
        self.assertIsNone(self.engine.run("complete", id="verify value",
                                         proved=["source read", "value entered"], failed=[])["value"])

    def test_identity_ignores_presentation(self):
        for result, obj in [("selected tests passed", "project"), ("receipt match recorded", "invoice")]:
            args = dict(result=result, object=obj)
            selected = self.engine.run("select", **args)["value"]
            renamed = deepcopy(self.doc)
            for row in renamed["records"]:
                if row["facts"]["kind"]["value"] == "method":
                    row["label"] += " renamed tool"
            encoded = json.dumps(renamed, indent=2).encode("utf-16")
            self.assertEqual(Engine(json.loads(encoded)).run("select", **args)["value"], selected)

    def test_withdrawal_and_replay(self):
        mapping = read("knowledge/mapping.json")
        refs = {(c["id"], c["revision"]) for c in read("sces/publication.json")["claims"]}
        pin = digest(encode(mapping))
        check_mapping(self.doc, mapping, expected_sha256=pin, selected=refs)
        refs.remove(("authorize-success", 1))
        self.assertIn("complete", impact(mapping, "sces:claim/authorize-success", "1")["retest"])
        with self.assertRaises(ValueError):
            check_mapping(self.doc, mapping, expected_sha256=pin, selected=refs)
        # Synthetic expired receipt. It is never written to the release or trusted for live use.
        receipt = encode({"status": "approved", "dataset": "task-index", "edition": "1.0.0",
                          "engine": "1.1.1", "document": digest(encode(self.doc)), "policy": "0"*64,
                          "report": "0"*64, "review": "0"*64, "evidence": digest(encode(self.doc["evidence"])),
                          "from": "2000-01-01T00:00:00Z", "until": "2000-01-03T00:00:00Z"})
        with self.assertRaises(DataError):
            Approval(receipt, expected_sha256=digest(receipt))
        historical = Approval(receipt, expected_sha256=digest(receipt), replay_at="2000-01-02T00:00:00Z")
        replay = Engine(self.doc, approval=historical)
        self.assertNotEqual(replay.run("find", query="review")["status"], "qualified")
        self.assertIsNone(self.engine.identity["approval"])

    def test_independent_decisions(self):
        from datetime import datetime, timezone
        from tools.kit import build
        from commons_engine import package_bytes

        directory = ROOT / "reviews/ti-v1"
        pins = {
            "science": "5a9ed6ccdd44f99034d26279a9ecead45b504b5a42cb7df7369e4cdfcb68c184",
            "operation": "b63ed586289319dc6d72b30adb4d96f3cefef1c5351484b976ecdd98c8e393fc",
            "technical": "f781d1593a92fadc1b8513b09f509bac33252197fb2a8230029130b0817278f2",
        }
        decisions = {}
        for role, pin in pins.items():
            path = directory / f"{role}-decision.json"
            self.assertEqual(digest(path.read_bytes()), pin)
            # These pinned reviewer logs include fractional timings outside the SCES registry.
            decisions[role] = json.loads(path.read_bytes())
        self.assertEqual(len({v["execution"] for v in decisions.values()}), 3)
        science, operation, technical = (decisions[role] for role in pins)
        self.assertEqual(science["decision"], "accepted")
        self.assertEqual(operation["decision"], "supported for the eight scoped operations only")
        self.assertEqual(technical["decision"], "PASS for technical candidate only")
        self.assertEqual(science["expires"], operation["expires"])
        self.assertLess(datetime.now(timezone.utc), datetime.fromisoformat(science["expires"]))
        for name, expected in science["sha256"].items():
            self.assertEqual(digest((ROOT / name).read_bytes()), expected, name)
        for name, expected in operation["artifacts_sha256"].items():
            self.assertEqual(digest((directory / name).read_bytes()), expected, name)
        self.assertEqual(operation["qualification"], technical["qualification"])
        self.assertEqual(operation["package_sha256"], digest(package_bytes(self.doc)))
        self.assertEqual(technical["sha256"]["../rep-one.zip"], digest(build()))
        self.assertEqual(technical["sha256"]["../rep-product.zip"], operation["package_sha256"])
        report = read("sces/publication.json")
        check_mapping(self.doc, read("knowledge/mapping.json"),
                      expected_sha256=operation["mapping_sha256"],
                      selected={(c["id"], c["revision"]) for c in report["claims"]})
