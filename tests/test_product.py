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
                         dict(task=29, intent=332, subgoal=41, method=59))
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
        receipt = encode({"status": "approved", "dataset": "task-index", "edition": "1.0.2",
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

    def test_ti02_replay(self):
        doc = read("history/ti-02/knowledge/knowledge.json")
        prior = Engine(doc)
        for case in read("history/ti-02/knowledge/cases.json"):
            answer = prior.run(case["operation"], **case["inputs"])
            expect = case["expect"]
            self.assertEqual(answer["status"], expect["status"])
            if "sha256" in expect:
                self.assertEqual(digest(encode(answer["value"])), expect["sha256"])
            else:
                self.assertEqual(answer["value"], expect["value"])


    def test_ti02_decisions(self):
        import subprocess
        from io import BytesIO
        from zipfile import ZipFile
        base = "8edb6de6d9c8bc3f2a021f5497431ecbac64eca9"
        archive = ZipFile(BytesIO(subprocess.check_output(["git", "archive", "--format=zip", base], cwd=ROOT)))
        self.addCleanup(archive.close)
        doc = read("history/ti-02/knowledge/knowledge.json")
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
        self.assertEqual(science["source_commit"], doc["source"])
        self.assertEqual(operation["source_commit"], doc["source"])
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
            self.assertEqual(digest(archive.read(path.relative_to(ROOT).as_posix())), expected, name)
        product = digest(package_bytes(doc))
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
            self.assertEqual(digest(archive.read(path.relative_to(ROOT).as_posix())), expected, name)
        ops = doc["rules"]["operations"]
        self.assertEqual(set(operation["operations"]), set(ops))
        for name, verdict in operation["operations"].items():
            self.assertEqual(verdict["decision"], "approve")
            self.assertEqual(verdict["sha256"], digest(encode(ops[name])))
        self.assertEqual(technical["sha256"]["product.zip"], product)
        self.assertEqual(technical["sha256"]["offline.zip"], "ae75e4b523b74f51fb868741f7c39738b6a8bec0d493bd916ac84a6381d5ad32")
        report = read("history/ti-02/sces/publication.json")
        check_mapping(doc, read("history/ti-02/knowledge/mapping.json"),
                      expected_sha256=operation["artifacts"]["../../index/knowledge/mapping.json"],
                      selected={(c["id"], c["revision"]) for c in report["claims"]})

    def test_attempts(self):
        from examples.client import attempt
        cases = read("research/ti03/expected.json")
        self.assertEqual(len(cases), 25)
        for i, c in enumerate(cases):
            row = self.engine.run("inspect", id=c["label"])["value"]
            key = row["id"]
            fields = ("proved", "failed", "cancelled")
            args = {k: c[k] for k in fields}
            answer = attempt(self.engine, key, str(i), **args)
            for field in ("eligible", "complete", "assess", "eligibleCompleted", "cancelled"):
                self.assertEqual(answer[field], c[field], (i, field))
            self.assertEqual(answer["id"], key)
            self.assertEqual(answer["attempt"], str(i))
            self.assertEqual(answer["evidence"], row["evidence"])
            self.assertEqual(set(answer["statuses"].values()), {"unqualified"})
            self.assertEqual(answer["identity"]["sha256"], self.engine.identity["sha256"])
            for prefix, field in [("eligibility", "preconditions"), ("outcome", "criteria")]:
                g = answer[prefix + "_requirements"]
                terms = row["facts"][field]["value"]
                self.assertEqual(g["missing"], sorted(t for t in terms
                                 if t not in c["proved"] and t not in c["failed"]))
                self.assertEqual(g["failed"], sorted(t for t in terms if t in c["failed"]))
            if i == 2:
                self.assertEqual(answer["eligibility_requirements"]["conflicting"],
                                 ["force approval privilege held"])
        for invalid in (row["label"], row["facts"]["parents"]["value"][0]):
            with self.assertRaises(ValueError):
                attempt(self.engine, invalid, "test", **args)

    def test_scoped_decomposition(self):
        rows = {r["id"]: r for r in self.doc["records"]}
        previous = read("history/ti-02/knowledge/knowledge.json")
        old = {r["id"]: r for r in previous["records"]}
        for key, prior in old.items():
            for name in ("label", "aliases"):
                self.assertEqual(rows[key][name], prior[name])
            for name in ("preconditions", "criteria", "options", "anyProof", "methods"):
                self.assertEqual(rows[key]["facts"][name]["value"], prior["facts"][name]["value"])
        empty = {k for k, r in old.items() if r["facts"]["kind"]["value"] == "task"
                 and not r["facts"]["parts"]["value"]}
        self.assertEqual(len(empty), 20)
        def check(key, state, names):
            facts = rows[key]["facts"]
            self.assertEqual(facts["decomposition"]["value"], state)
            parts = self.engine.run("components", id=key)["value"]
            self.assertEqual(set(parts), set(facts["parts"]["value"]))
            self.assertEqual({rows[k]["label"] for k in parts}, names)
            for k in parts:
                self.assertEqual(rows[k]["facts"]["parents"]["value"], [key])
        def labels(text):
            return set() if text in ("", "-", "?") else set(text.split(","))
        for line in (ROOT / "research/ti03/decisions.psv").read_text(encoding="utf8").splitlines():
            code, state, shared, routes, _ = line.split("|")
            ref = f"structure-{code}@1"
            key, = [k for k in empty if ref in rows[k]["evidence"]]
            empty.remove(key)
            check(key, state, labels(shared))
            methods = read(f"sces/records/claim/path-{code}-method--1.json")
            names = json.loads(methods["value"])["shared"]["methods"]
            for name, parts in zip(names, routes.split(";"), strict=True):
                target, = [k for k in rows[key]["facts"]["methods"]["value"] if rows[k]["label"] == name]
                check(target, {"?": "incomplete", "-": "atomic"}.get(parts, "documented"), labels(parts))
        self.assertFalse(empty)

    def check_offline_kits(self, pins, reviewers):
        from datetime import datetime, timezone
        from pathlib import Path
        import subprocess
        from unittest.mock import patch
        from tools.kit import build

        # A separate technical decision covers the README-only repack.
        raw = (ROOT / "reviews/ti-03-readme/technical-decision.json").read_bytes()
        self.assertEqual(digest(raw), "7327b7079987f8bfd7095a8dea52688afe2ad80c35609a00ed3de2d64b5a72fc")
        review = json.loads(raw)
        self.assertEqual(review["decision"], "PASS")
        self.assertNotIn(review["execution"].split("/")[0], reviewers)
        self.assertLess(datetime.now(timezone.utc), datetime.fromisoformat(review["expires"]))
        self.assertEqual(review["product_sha256"], pins["product"])
        self.assertEqual(review["original_offline_sha256"], pins["offline"])
        # The status explanation has a separate, exact technical review.
        raw = (ROOT / "reviews/ti-03-status/technical-decision.json").read_bytes()
        self.assertEqual(digest(raw), "39f6d8de3ad072346d127adb60b7347687bb22115d0b7884a9230e841534e0b8")
        current = json.loads(raw)
        self.assertEqual(current["decision"], "PASS")
        self.assertNotIn(current["execution"].split("/")[0], reviewers | {review["execution"].split("/")[0]})
        self.assertLess(datetime.now(timezone.utc), datetime.fromisoformat(current["expires"]))
        self.assertEqual(current["product_sha256"], pins["product"])
        self.assertEqual(current["original_offline_sha256"], review["offline_sha256"])
        self.assertEqual(current["original_readme_sha256"], review["readme_sha256"])
        readme = ROOT / "README.md"
        self.assertEqual(digest(readme.read_bytes()), current["readme_sha256"])
        self.assertEqual(digest(build()), current["offline_sha256"])

        # Reconstruct both earlier kits with the README of the corresponding
        # base. Keep every other byte and the builder unchanged.
        read_bytes = Path.read_bytes

        def historical(decision):
            prior = subprocess.check_output(
                ["git", "--no-replace-objects", "show", decision["base"] + ":README.md"], cwd=ROOT)
            self.assertEqual(digest(prior), decision["original_readme_sha256"])

            def replay(path):
                return prior if path == readme else read_bytes(path)

            with patch.object(Path, "read_bytes", replay):
                return build()

        self.assertEqual(digest(historical(review)), pins["offline"])
        previous = historical(current)
        self.assertEqual(digest(previous), review["offline_sha256"])
        from examples.with_credits import build as with_credits
        self.assertTrue(with_credits(previous, (ROOT / "ATTRIBUTION.md").read_bytes()))

    def test_policy_trace(self):
        policy = self.doc["evidence"]["policy"]
        self.assertEqual(policy["status"], "policy")
        operations = self.doc["rules"]["operations"]
        seen = set()
        for case in self.cases:
            name = case["operation"]
            if name in seen:
                continue
            self.assertIn("policy", operations[name]["evidence"])
            result = self.engine.run(name, **case["inputs"])
            self.assertIsNone(result["identity"]["approval"])
            self.assertEqual(result["trace"][0]["evidence"]["policy"], policy)
            self.assertEqual(result["status"], "unqualified")
            seen.add(name)
        self.assertEqual(seen, set(operations))
        self.assertEqual(len(seen), 10)

    def test_attribution_companion(self):
        from io import BytesIO
        from zipfile import ZipFile

        from examples.with_credits import build
        from tools.kit import build as offline_kit

        kit = offline_kit()
        credit = (ROOT / "ATTRIBUTION.md").read_bytes()
        self.assertIn(b"Software Commons Task Index contributors", credit)
        raw = build(kit, credit)
        self.assertEqual(raw, build(kit, credit))
        files = {"offline.zip": kit, "ATTRIBUTION.md": credit}
        for name in ("LICENSE", "LICENSE-DATA", "NOTICE"):
            files[name] = (ROOT / name).read_bytes()
        with ZipFile(BytesIO(raw)) as archive:
            self.assertEqual(archive.namelist(), sorted([*files, "SHA256SUMS"]))
            for name, expected in files.items():
                self.assertEqual(archive.read(name), expected, name)
            expected = "".join(f"{digest(data)}  {name}\n" for name, data in sorted(files.items()))
            self.assertEqual(archive.read("SHA256SUMS"), expected.encode())
        with self.assertRaisesRegex(ValueError, "offline kit"):
            build(kit + b" ", credit)
        with self.assertRaisesRegex(ValueError, "attribution guide"):
            build(kit, credit[:-1])

    def test_ti03_decisions(self):
        from datetime import datetime, timezone
        from commons_engine import package_bytes

        folder = ROOT / "reviews/ti-03"
        receipt = folder / "manifest.json"
        self.assertEqual(digest(receipt.read_bytes()), "734a218a267117e81bccbd40b2b98eed3d3d680d7bcaf02416187a8e92653ed5")
        pins = json.loads(receipt.read_bytes())
        self.assertEqual(pins["source"], self.doc["source"])
        for name, expected in pins["inputs"].items():
            self.assertEqual(digest((ROOT / name).read_bytes()), expected, name)
        reviewers = set()
        for name, disposition in pins["verdicts"].items():
            item = json.loads((folder / name).read_bytes())
            self.assertEqual(item.get("decision", item.get("verdict")), disposition)
            self.assertLess(datetime.now(timezone.utc), datetime.fromisoformat(item.get("expires", item.get("expiry"))))
            reviewers.add(item["execution"].split("/")[0])
        self.assertEqual(len(reviewers), 3)
        tech = json.loads((folder / "technical/technical-decision.json").read_bytes())
        self.assertEqual(tech["head"], pins["head"])
        self.assertEqual(tech["sha256"]["offline.zip"], pins["offline"])
        self.assertEqual(tech["sha256"]["product.zip"], pins["product"])
        op = json.loads((folder / "ops-review/operation-decision.json").read_bytes())
        self.assertEqual({k: v["sha256"] for k, v in op["verdicts"].items()}, pins["operations"])
        science = json.loads((folder / "science-review/science-decision.json").read_bytes())
        self.assertEqual(science["sha256"]["qualification.json"],
                         pins["inputs"]["sces/releases/ti-03/qualification.json"])
        self.assertEqual(pins["product"], digest(package_bytes(self.doc)))
        self.check_offline_kits(pins, reviewers)
        self.assertEqual(pins["operations"], {k: digest(encode(op))
                                             for k, op in self.doc["rules"]["operations"].items()})
        report = read("sces/publication.json")
        check_mapping(self.doc, read("knowledge/mapping.json"),
                      expected_sha256=pins["inputs"]["knowledge/mapping.json"],
                      selected={(c["id"], c["revision"]) for c in report["claims"]})

    def test_retained_attempt(self):
        from examples.client import attempt
        from examples.snapshot import snapshot

        for row in self.doc["records"]:
            facts = {k: v["value"] for k, v in row["facts"].items()}
            if facts["kind"] != "method":
                continue
            proved = (facts["preconditions"] + facts["options"][:1]
                      + facts["criteria"] + facts["anyProof"][:1])
            failed = []
            args = dict(proved=proved, failed=failed, cancelled=False)
            baseline = attempt(self.engine, row["id"], "first", **args)
            result = snapshot(self.engine, row["id"], "first", **args)
            self.assertEqual({k: result[k] for k in baseline}, baseline)
            self.assertTrue(result["eligibleCompleted"])
            saved = encode(result)
            proved.clear()
            failed.extend(facts["preconditions"])
            second = snapshot(self.engine, row["id"], "second", **args)
            self.assertFalse(second["eligibleCompleted"])
            self.assertEqual(second["eligible"], "ineligible")
            self.assertEqual(encode(result), saved)
            replay = snapshot(self.engine, row["id"], "first", cancelled=False,
                              **result["observations"])
            self.assertEqual(result, replay)

    def test_attempt_parts_and_boundaries(self):
        from examples.snapshot import snapshot

        def key(label):
            return self.engine.run("inspect", id=label)["value"]["id"]

        def read_attempt(method, **options):
            args = dict(proved=[], failed=[], cancelled=False)
            return snapshot(self.engine, method, "case", **(args | options))

        route = key("Receive via input and internal transfer")
        event = read_attempt(route)
        self.assertEqual(event["objective"]["id"], key("Record goods in warehouse stock"))
        self.assertEqual([v["label"] for v in event["objective"]["components"]],
                         ["Validate the warehouse receipt"])
        self.assertEqual({v["label"] for v in event["method"]["components"]},
                         {"Record receipt into the input location",
                          "Validate the linked internal transfer to stock"})
        self.assertEqual((event["eligible"], event["complete"], event["assess"]),
                         ("unknown", "unknown", "unknown"))
        self.assertEqual(read_attempt(key("Renew at a branch"))["method"]["decomposition"],
                         "incomplete")
        scanner = key("Scanner entry")
        self.assertIsNone(read_attempt(scanner)["method"]["decomposition"])
        self.assertEqual(read_attempt(scanner, cancelled=True)["assess"], "cancelled")
        both = ["scanner available"]
        self.assertEqual(read_attempt(scanner, proved=both, failed=both)["eligible"], "conflicting")
        for bad in ({"proved": "scanner available"}, {"failed": None}, {"cancelled": 1}):
            with self.assertRaises(ValueError):
                read_attempt(scanner, **bad)
        for invalid in ("Scanner entry", key("Enter source values"), key("Read source value")):
            with self.assertRaises(ValueError):
                read_attempt(invalid)
        prior = Engine.open(ROOT / "history/ti-02/knowledge")
        with self.assertRaises(ValueError):
            snapshot(prior, scanner, "case", proved=[], failed=[], cancelled=False)


class ReviewHoldTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from examples.review_hold import Review

        cls.review = Review(ROOT / "knowledge")
        cls.scan = dict(method_id="4beb85ec5e564c0ead976bea5a72c83c", attempt_id="scan-1",
                        proved=["source available", "scanner available"], failed=[], cancelled=False)

    def test_shared_rules(self):
        success, role = "path-grant-success@1", "path-grant-responsibility@1"
        for holds, expected in [
            ([], ("eligible", "unknown", "unknown")),
            (["path-grant-information@1"], ("eligible", "unknown", "unknown")),
            ([success], ("eligible", None, None)),
            ([role], (None, "unknown", "unknown")),
            ([role, success], (None, None, None)),
        ]:
            attempt = encode(self.scan)
            result = self.review.view(attempt, encode(holds))
            self.assertEqual(result, self.review.view(attempt, encode(holds[::-1])))
            self.assertEqual(result["attempt_sha256"], digest(attempt))
            self.assertEqual(result["holds"], sorted(holds))
            self.assertEqual(result["method_holds"], [])
            self.assertIsNone(result["identity"]["approval"])
            for name, value in zip(("eligible", "complete", "assess"), expected):
                key = role if name == "eligible" else success
                self.assertEqual(result["decisions"][name], {
                    "value": value, "reader_status": "unqualified" if value else None,
                    "rule_holds": [key] if key in holds else [],
                })

    def test_direct_hold(self):
        attempt = encode(self.scan | {"proved": self.scan["proved"] + [
            "source read", "value entered", "value entered by scanner"]})
        baseline = self.review.view(attempt, b"[]")
        self.assertEqual(baseline["decisions"]["complete"]["value"], "complete")
        for key in ("path-enter-information@1", "path-enter-success@1"):
            result = self.review.view(attempt, encode([key]))
            self.assertEqual(set(result), {"identity", "method_id", "attempt_sha256", "holds",
                                           "method_holds", "decisions", "notice"})
            self.assertEqual(result["method_holds"], [key])
            for name in ("eligible", "complete", "assess"):
                shared = key == "path-enter-success@1" and name != "eligible"
                self.assertEqual(result["decisions"][name], {
                    "value": None, "reader_status": None, "rule_holds": [key] if shared else [],
                })
            for text in (b"Scanner entry", b"scanner available", b"scan-1", b"source read"):
                self.assertNotIn(text, encode(result))
        self.assertEqual(self.review.view(attempt, b"[]"), baseline)

    def test_outcomes_and_input_errors(self):
        from examples.review_hold import Review

        for updates, expected in [
            ({"cancelled": True}, "cancelled"),
            ({"proved": ["source read"]}, "partial"),
            ({"failed": ["source read"]}, "failed"),
            ({"proved": ["source read"], "failed": ["source read"], "cancelled": True}, "conflicting"),
        ]:
            result = self.review.view(encode(self.scan | updates), b"[]")
            self.assertEqual(result["decisions"]["assess"]["value"], expected)
        key = "path-enter-information@1"
        for invalid in (None, {}, key, [key, key], [key, None], ["policy"], ["path-grant-success@2"]):
            with self.assertRaises(ValueError):
                self.review.view(encode(self.scan), encode(invalid))
        for invalid in ({"method_id": "Scanner entry"}, {"failed": [False]}, {"cancelled": 1},
                        {"proved": None}, {"attempt_id": " "}, {"other": []}):
            with self.assertRaises(ValueError):
                self.review.view(encode(self.scan | invalid), encode([key]))
        with self.assertRaises(ValueError):
            self.review.view(b'{"proved":[],' + encode(self.scan)[1:], b"[]")
        with self.assertRaises(ValueError):
            Review(ROOT / "history/ti-02/knowledge")


class StashReplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from examples.stash_replay import replay

        cls.rows = replay(ROOT / "knowledge")

    def test_recovery_checkpoint(self):
        expected = [
            ("apply-retained", "eligible", "complete", "complete", True),
            ("pop-automatic", "eligible", "complete", "complete", True),
            ("conflict-open", "eligible", "failed", "failed", False),
            ("removal-unknown", "eligible", "unknown", "partial", False),
            ("still-listed-at-cutoff", "eligible", "failed", "failed", False),
            ("manual-before-cutoff", "eligible", "complete", "complete", True),
            ("removal-disputed", "eligible", "conflicting", "conflicting", False),
            ("intent-unknown", "unknown", "complete", "complete", False),
            ("cancelled", "eligible", "complete", "cancelled", False),
        ]
        keys = ("attempt", "eligible", "complete", "assess", "eligibleCompleted")
        self.assertEqual([tuple(row[k] for k in keys) for row in self.rows], expected)
        for row in self.rows:
            self.assertEqual(set(row["statuses"].values()), {"unqualified"})
            self.assertIsNone(row["identity"]["approval"])
            self.assertEqual(row["scope"], "Git-2.51.0")
            self.assertEqual(row["objective"]["id"], "9d45455e4aea56368079caafc00ef266")
            self.assertEqual(row["cancelled"], row["attempt"] in ("removal-disputed", "cancelled"))

        applied, automatic, _, missing, retained, manual, disputed, intent, _ = self.rows
        self.assertEqual(applied["id"], "6417184b107a50de805259f09757bfb0")
        self.assertEqual({row["id"] for row in self.rows[1:]}, {"fc2759b341ef5246b881f2f565108bc7"})
        self.assertIn("stash retained", applied["observations"]["proved"])
        self.assertEqual(applied["method"]["components"], [])
        self.assertEqual(automatic["observations"], manual["observations"])
        self.assertIsNot(automatic["observations"]["proved"], manual["observations"]["proved"])
        self.assertEqual(intent["eligibility_requirements"]["missing"], ["removal intended"])
        for row, state in [(missing, "missing"), (retained, "failed"), (disputed, "conflicting")]:
            self.assertEqual(row["outcome_requirements"][state],
                             ["entry removed after successful application"])
            part, = row["method"]["components"]
            self.assertEqual(part["id"], "3b5b5b64293c5c41a8f45b51b2a7228d")

    def test_selected_stash_claims_and_holds(self):
        from examples.review_hold import Review

        selected = read("sces/releases/ti-03/claims.json")
        source = {"kind": "source", "id": "gitstash", "revision": 1}
        claims = sorted(f"{item['claim']['id']}@{item['claim']['revision']}" for item in selected
                        if any(d["basis"] == source for d in item["dependencies"]))
        self.assertEqual(claims, [
            "path-recover-exception@1", "path-recover-information@1", "path-recover-intent@1",
            "path-recover-responsibility@1", "path-recover-success@1", "structure-recover@1",
        ])
        review = Review(ROOT / "knowledge")
        for row in self.rows:
            self.assertEqual(sorted(row["evidence"]), claims)
        for row in self.rows[:2]:
            attempt = encode(dict(method_id=row["id"], attempt_id=row["attempt"],
                                  cancelled=row["cancelled"], **row["observations"]))
            for claim in claims:
                held = review.view(attempt, encode([claim]))
                self.assertEqual(held["method_holds"], [claim])
                for decision in held["decisions"].values():
                    self.assertIsNone(decision["reader_status"])
                    self.assertIsNone(decision["value"])

    def test_reject_previous_product(self):
        from examples.stash_replay import replay

        with self.assertRaises(ValueError):
            replay(ROOT / "history/ti-02/knowledge")


class ReceivingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = Engine.open(ROOT / "knowledge")
        cls.request = read("examples/receiving.json")

    def test_input_is_a_checkpoint(self):
        from examples.snapshot import snapshot

        row = snapshot(self.engine, **self.request)
        self.assertEqual(row["id"], "a106adcafcba5579857e818cabfd0c6d")
        self.assertEqual(set(row["statuses"].values()), {"unqualified"})
        self.assertEqual((row["eligible"], row["complete"], row["assess"]),
                         ("eligible", "unknown", "partial"))
        self.assertFalse(row["eligibleCompleted"])
        self.assertEqual(row["outcome_requirements"]["missing"],
                         ["internal transfer validated", "stock updated"])
        self.assertIn("path-receive-responsibility@1", row["evidence"])
        self.assertIn("path-receive-success@1", row["evidence"])

    def test_transfer_does_not_prove_routing(self):
        from examples.snapshot import snapshot

        token = "correct input location selected"
        observed = [v for v in self.request["proved"] if v != token]
        observed.extend(["internal transfer validated", "stock updated"])
        for yes, no, decision in [
            ([token], [], "eligible"), ([], [], "unknown"),
            ([], [token], "ineligible"), ([token], [token], "conflicting"),
        ]:
            with self.subTest(decision=decision):
                request = dict(self.request, attempt_id=decision, proved=observed + yes, failed=no)
                row = snapshot(self.engine, **request)
                self.assertEqual(row["eligible"], decision)
                self.assertEqual((row["complete"], row["assess"]), ("complete", "complete"))
                self.assertEqual(row["eligibleCompleted"], decision == "eligible")
