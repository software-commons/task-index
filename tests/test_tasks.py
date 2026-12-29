import shutil
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

from commons_engine import DataError, Engine, encode, parse
from examples.client import scenario
from tools.build import FIXTURES, build, load


class TaskTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.path = Path(tmp.name) / "kit.zip"
        cls.path.write_bytes(build())
        cls.engine = Engine.open(cls.path)

    def test_replay(self):
        self.assertEqual(self.path.read_bytes(), build())
        with ZipFile(self.path) as z:
            doc = parse(z.read("knowledge.json"))
        doc["records"].reverse()
        other = Engine(doc)
        self.assertEqual(other.run("find", query="review")["value"],
                         self.engine.run("find", query="review")["value"])
        self.assertEqual(self.engine.describe()["records"], 12)
        self.assertEqual(len(self.engine.describe()["operations"]), 8)

    def test_invoice(self):
        for task, proved, failed, expected in [
            ("Approve invoice", ["support", "agreement"], [], None),
            ("Approve invoice", ["support", "approval"], [], None),
            ("Approve invoice", ["support", "approval", "authority"], [], True),
            ("Match invoice", ["agreement"], [], None),
            ("Match invoice", ["support"], ["agreement"], False),
            ("Match invoice", ["support", "agreement"], ["agreement"], False),
            ("Match invoice", ["support", "agreement"], [], True),
            ("Verify value", ["stored"], [], None),
            ("Enter value", ["stored"], [], True),
        ]:
            with self.subTest(task=task, proved=proved, failed=failed):
                answer = self.engine.run("complete", id=task, proved=proved, failed=failed)
                self.assertIs(answer["value"], expected)
                self.assertEqual(answer["status"], "unresolved" if expected is None else "unqualified")
                self.assertTrue(answer["trace"][0]["evidence"])
                self.assertIn("proof", answer["explanation"])

    def test_dispositions(self):
        for proved, failed, cancelled, state in [
            ([], [], False, "unknown"), (["support"], [], False, "partial"),
            ([], ["agreement"], False, "failed"), (["support", "agreement"], [], True, "cancelled"),
            (["support", "agreement"], [], False, "complete"),
        ]:
            answer = self.engine.run("assess", id="Match invoice", proved=proved, failed=failed,
                                     cancelled=cancelled)
            self.assertEqual(answer["value"], state)

    def test_distinctions(self):
        self.assertEqual(len(self.engine.run("find", query="REVIEW")["value"]), 3)
        with self.assertRaises(DataError):
            self.engine.run("inspect", id="review")
        with self.assertRaises(DataError):
            self.engine.run("complete", id="Match invoice", proved=True, failed=[])
        for left, right, equal in [("Manual comparison", "Software-assisted comparison", True),
                                   ("Enter value", "Verify value", False)]:
            diff = self.engine.run("compare", left=left, right=right)["value"]
            self.assertTrue(diff["output"]["equal"])
            self.assertEqual(diff["criteria"]["equal"], equal)
        self.assertEqual(self.engine.run("select", result="invoice reconciled",
                                         object="revision")["value"]["matched"], [])

    def test_graph_and_read_only(self):
        first = self.engine.run("inspect", id="locate order")["value"]
        key = first["id"]
        first["label"] = "changed"
        self.assertNotEqual(self.engine.run("inspect", id=key)["value"]["label"], "changed")
        for name in ["Match invoice", "Approve invoice"]:
            self.assertEqual(self.engine.run("components", id=name)["value"], [key])
        self.assertEqual(len(self.engine.run("components", id="resolve invoice")["value"]), 2)
        facts = self.engine.run("inspect", id="Match invoice")["value"]["facts"]
        self.assertIn("resubmit", facts["remedies"]["value"][0])

    def test_offline_consumer(self):
        for case, unit in [(("invoice reconciled", "invoice", "Approve invoice"), "one invoice"),
                           (("checks passed", "revision", "Build revision"), "one revision")]:
            view = scenario(self.engine, *case)
            self.assertEqual(view["task"]["unit"], unit)
            self.assertEqual(len(view["alternatives"]), 2)
            self.assertEqual(view["task"]["id"], view["comparison"]["left"])
            self.assertEqual(len({item["id"] for item in view["alternatives"]}), 2)
            self.assertNotIn("workflow", view)
            self.assertEqual(view["identity"]["sha256"], self.engine.identity["sha256"])
            self.assertFalse(view["comparison"]["criteria"]["equal"])

    def test_corrupt_kit(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "bad.zip"
            with ZipFile(self.path) as source, ZipFile(bad, "w") as target:
                for name in source.namelist():
                    data = source.read(name)
                    target.writestr(name, data + b" " if name.endswith("schema.json") else data)
            with self.assertRaises(DataError):
                Engine.open(bad)

    def test_bad_records(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "fixtures"
            shutil.copytree(FIXTURES, root)
            path = next((root / "entities").rglob("*.json"))
            row = parse(path.read_bytes())
            for target in [row["id"], "0" * 32]:
                path.write_bytes(encode(dict(row, links={"requires": [target]})))
                with self.assertRaises(ValueError):
                    load(root)
            path.write_bytes(encode(row))
            duplicate = root / "entities" / "wrong" / path.name
            duplicate.parent.mkdir()
            shutil.copy(path, duplicate)
            with self.assertRaises(ValueError):
                load(root)
            path.unlink()
            with self.assertRaises(ValueError):
                load(root)

    def test_history(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "fixtures"
            shutil.copytree(FIXTURES, root)
            before = {p: p.read_bytes() for p in root.rglob("*.json")}
            key = self.engine.run("inspect", id="Build revision")["value"]["id"]
            path = root / "entities" / key[:2] / f"{key}.json"
            row = parse(before.pop(path))
            row["aliases"].append(row["label"])
            row.update(label="Generate artifact", state="retired")
            path.write_bytes(encode(row))
            kit = root / "next.zip"
            kit.write_bytes(build(root))
            next_engine = Engine.open(kit)
            self.assertEqual(next_engine.run("inspect", id="Build revision")["value"]["id"], key)
            args = dict(id=key, proved=["built"], failed=[])
            self.assertIsNone(next_engine.run("complete", **args)["value"])
            self.assertTrue(self.engine.run("complete", **args)["value"])
            self.assertTrue(all(p.read_bytes() == raw for p, raw in before.items()))

    def test_compatible_extension(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "fixtures"
            shutil.copytree(FIXTURES, root)
            row = next(row for row in load(root).values() if row["label"] == "Build revision")
            key = "e" * 32
            row.update(id=key, label="Archive revision", aliases=[], outcome="revision archived",
                       criteria=["archived"], output="archive")
            path = root / "entities" / key[:2] / f"{key}.json"
            path.parent.mkdir(exist_ok=True)
            path.write_bytes(encode(row))
            kit = root / "extended.zip"
            kit.write_bytes(build(root))
            engine = Engine.open(kit)
            self.assertTrue(engine.run("complete", id=key, proved=["archived"], failed=[])["value"])
            self.assertIsNone(engine.run("complete", id=key, proved=["built"], failed=[])["value"])
            self.assertEqual(scenario(engine, "revision archived", "revision", "Build revision")["task"]["label"],
                             "Archive revision")
