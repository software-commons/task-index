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
        key, = self.engine.run("select", result="receipt match recorded", object="invoice")["value"]["matched"]
        proof = ["receipt available", "within applicable tolerance", "match executed"]
        for proved, failed, expected in [(proof[1:], [], "unknown"), (proof[:1], [proof[1]], "failed"),
                                         (proof, [], "complete"), (proof, proof[:1], "conflicting")]:
            self.assertEqual(self.decide("complete", key, proved, failed), expected)
        self.assertEqual(self.decide("complete", "Record manual invoice approval", proof), "unknown")
        self.assertEqual(self.decide("complete", "Check entered data", ["source read", "value entered"]), "unknown")

    def decide(self, name, key, proved, failed=(), **extra):
        answer = self.engine.run(name, id=key, proved=list(proved), failed=list(failed), **extra)
        self.assertEqual(answer["status"], "unqualified")
        self.assertFalse(answer["unknown"])
        return answer["value"]

    def test_population(self):
        from collections import Counter
        from itertools import combinations
        records = {r["id"]: r for r in self.doc["records"]}
        old = read("history/ti-v1/knowledge/knowledge.json")
        self.assertTrue({r["id"] for r in old["records"]} <= records.keys())
        self.assertEqual(Counter(r["facts"]["kind"]["value"] for r in records.values()),
                         dict(task=29, intent=332, subgoal=10, method=59))
        pairs = 0
        for key, record in records.items():
            f = {k: x["value"] for k, x in record["facts"].items()}
            self.assertEqual(self.engine.run("inspect", id=key)["status"], "unqualified")
            for term in [record["label"], *record["aliases"]]:
                self.assertEqual(self.engine.run("inspect", id=term)["value"]["id"], key)
            for path in f["methods"]:
                self.assertEqual(records[path]["facts"]["parents"]["value"], [key])
            for a, b in combinations(f["methods"], 2):
                difference = self.engine.run("compare", left=a, right=b)["value"]
                self.assertTrue(difference["outcome"]["equal"])
                self.assertFalse(difference["criteria"]["equal"])
                self.assertTrue(any(not difference[k]["equal"] for k in ("inputs", "preconditions", "accountable")))
                pairs += 1
            if f["kind"] in {"intent", "subgoal"}:
                self.assertEqual(self.decide("complete", key, []), "inapplicable")
                self.assertEqual(self.decide("eligible", key, []), "inapplicable")
            if f["kind"] == "task":
                self.assertEqual(self.engine.run("select", object=f["object"], result=f["outcome"])
                                 ["value"]["matched"], [key])
            if f["kind"] == "method":
                self.assertTrue(f["criteria"] and f["preconditions"])
                self.assertNotEqual(self.decide("complete", key, f["preconditions"] + f["options"]), "complete")
        self.assertEqual(pairs, 37)

    def test_condition_matrix(self):
        for r in self.doc["records"]:
            key = r["id"]
            f = {k: x["value"] for k, x in r["facts"].items()}
            for op, mandatory, options, good, bad in [
                ("complete", "criteria", "anyProof", "complete", "failed"),
                ("eligible", "preconditions", "options", "eligible", "ineligible"),
            ]:
                if not f[mandatory]:
                    continue
                terms, choices = set(f[mandatory]), set(f[options])
                for term in terms:
                    known = (terms - {term}) | (choices - {term})
                    self.assertEqual(self.decide(op, key, known), "unknown")
                    self.assertEqual(self.decide(op, key, known, [term]), bad)
                    self.assertEqual(self.decide(op, key, known | {term}, [term]), "conflicting")
                if choices and not choices & terms:
                    self.assertEqual(self.decide(op, key, terms, choices - {min(choices)}), "unknown")
                    self.assertEqual(self.decide(op, key, terms, choices), bad)
                    for term in choices & (choices - terms):
                        self.assertEqual(self.decide(op, key, terms | {term}, (choices - terms) - {term}), good)

    def test_outcome_boundaries(self):
        report = ["error identified", "error reported to supervisor"]
        for name, result in [("Address entry error", "complete"), ("Report to supervisor", "complete"),
                             ("Correct the entry", "unknown")]:
            self.assertEqual(self.decide("complete", name, report), result)
        self.assertEqual(self.decide("complete", "Verify a test set", ["tests run"]), "unknown")
        self.assertEqual(self.decide("complete", "Post a class assignment", ["schedule saved"]), "unknown")
        self.assertEqual(self.decide("complete", "Privileged manual approval", ["initiated status"]), "unknown")
        self.assertEqual(self.decide("eligible", "Privileged manual approval",
                                     ["workflow in use", "force approval enabled"]), "unknown")
        self.assertEqual(self.decide("eligible", "Resubmit approved invoice after listed change",
                                     ["workflow in use", "workflow or manually approved"]), "unknown")
        for alias in ["review", "verify value", "approve invoice", "run tests", "submit invoice",
                      "report error", "compile project", "build revision"]:
            with self.assertRaises(DataError):
                self.engine.run("inspect", id=alias)

    def test_historical_replay(self):
        doc = read("history/ti-v1/knowledge/knowledge.json")
        prior = Engine(doc)
        for case in read("history/ti-v1/knowledge/cases.json"):
            answer = prior.run(case["operation"], **case["inputs"])
            expect = case["expect"]
            self.assertEqual(answer["status"], expect["status"])
            if "sha256" in expect:
                self.assertEqual(digest(encode(answer["value"])), expect["sha256"])
            else:
                self.assertEqual(answer["value"], expect["value"])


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
        refs.remove(("path-authorize-success", 1))
        self.assertIn("complete", impact(mapping, "sces:claim/path-authorize-success", "1")["retest"])
        with self.assertRaises(ValueError):
            check_mapping(self.doc, mapping, expected_sha256=pin, selected=refs)
        # Synthetic expired receipt. It is never written to the release or trusted for live use.
        receipt = encode({"status": "approved", "dataset": "task-index", "edition": "1.0.1",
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
        import io
        import subprocess
        import zipfile
        base = "04897e085869c53657c014a8156c9fa1264fcf34"
        prior = subprocess.check_output(["git", "archive", "--format=zip", base], cwd=ROOT)
        with zipfile.ZipFile(io.BytesIO(prior)) as archive:
            for name, expected in science["sha256"].items():
                self.assertEqual(digest(archive.read(name)), expected, name)
        for name, expected in operation["artifacts_sha256"].items():
            self.assertEqual(digest((directory / name).read_bytes()), expected, name)
        self.assertEqual(operation["qualification"], technical["qualification"])
        previous = read("history/ti-v1/knowledge/knowledge.json")
        self.assertEqual(operation["package_sha256"], digest(package_bytes(previous)))
        self.assertEqual(technical["sha256"]["../rep-product.zip"], operation["package_sha256"])
        report = read("history/ti-v1/publication.json")
        check_mapping(previous, read("history/ti-v1/knowledge/mapping.json"),
                      expected_sha256=operation["mapping_sha256"],
                      selected={(c["id"], c["revision"]) for c in report["claims"]})

    def test_current_decisions(self):
        from datetime import datetime, timezone
        from commons_engine import package_bytes
        from tools.kit import build

        folder = ROOT / "reviews/ti-02"
        pins = {
            "science-decision.json": "d28f56dea164f23594bc82810b1bb191120aa6fb6b5501e1a537448605b44886",
            "operation-review/operation-decision.json": "a1c9be95495af73686ebb014c1b655f66c3eeb5bd2719c852de214d3542dbe00",
            "technical-decision.json": "743b54566a98b9e5efbd4e466062e3fd2604face23bf8b240b424250531f4658",
        }
        decisions = []
        for name, pin in pins.items():
            raw = (folder / name).read_bytes()
            self.assertEqual(digest(raw), pin)
            item = json.loads(raw)
            self.assertLess(datetime.now(timezone.utc), datetime.fromisoformat(item["expires"]))
            decisions.append(item)
        self.assertEqual(len({x["execution"].split("/")[0] for x in decisions}), 3)
        science, operation, technical = decisions
        self.assertEqual(science["decision"], "accepted")
        self.assertEqual(operation["decision"], "approve")
        self.assertEqual(technical["decision"], "PASS for technical candidate only")
        self.assertEqual(science["source_commit"], self.doc["source"])
        self.assertEqual(operation["source_commit"], self.doc["source"])
        self.assertEqual(technical["head"], "397bc1470cd21f523e2985133f5f6dad5e8a994d")
        releases = ROOT / "sces/releases/ti-02"
        for name, expected in science["sha256"].items():
            if name.startswith("index/"):
                path = ROOT / name[6:]
            elif name in ("refine/qualification.json", "refine/claims.json"):
                path = releases / name[7:]
            elif name.startswith("refine/"):
                path = folder / name[7:]
            else:
                continue  # External standards are pinned by their own protected workflows.
            self.assertEqual(digest(path.read_bytes()), expected, name)
        product = digest(package_bytes(self.doc))
        for name, expected in operation["artifacts"].items():
            if name.startswith("../../index/"):
                path = ROOT / name[12:]
            elif name in ("../qualification.json", "../claims.json"):
                path = releases / name[3:]
            elif name == "../product.zip":
                self.assertEqual(expected, product)
                continue
            elif "/" not in name:
                path = folder / "operation-review" / name
            else:
                continue  # External engine and policy.
            self.assertEqual(digest(path.read_bytes()), expected, name)
        ops = self.doc["rules"]["operations"]
        self.assertEqual(set(operation["operations"]), set(ops))
        for name, verdict in operation["operations"].items():
            self.assertEqual(verdict["decision"], "approve")
            self.assertEqual(verdict["sha256"], digest(encode(ops[name])))
        self.assertEqual(technical["sha256"]["product.zip"], product)
        self.assertEqual(technical["sha256"]["offline.zip"], digest(build()))
        report = read("sces/publication.json")
        check_mapping(self.doc, read("knowledge/mapping.json"),
                      expected_sha256=operation["artifacts"]["../../index/knowledge/mapping.json"],
                      selected={(c["id"], c["revision"]) for c in report["claims"]})
