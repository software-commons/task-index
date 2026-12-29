"""Expansion checks against the independent table in research/ti03/expected.md."""
import unittest

from commons_engine import Engine
from tools.rules import decide


def fixture(required, choices):
    fields = dict(kind="method", state="active", criteria=required, anyProof=choices,
                  preconditions=required, options=choices)
    types = {k: "strings" if isinstance(v, list) else "string" for k, v in fields.items()}
    row = dict(id="a"*32, label="Expansion", aliases=[], links=[], evidence=["sample"],
               facts={k: dict(value=v, evidence=["sample"]) for k, v in fields.items()})
    operations = {}
    for name in ("eligible", "complete", "assess"):
        inputs = {"proved": "strings", "failed": "strings"}
        if name == "assess":
            inputs["cancelled"] = "boolean"
        operations[name] = dict(kind="rule", inputs=inputs, output="string",
                                evidence=["sample"], explanation="Synthetic " + name,
                                expression=decide([row], name == "eligible", name == "assess"))
    return dict(contract="software-commons/1.0", dataset="task-index-synthetic",
                edition="0.1.0", source="a"*40, requires=["rule"],
                schema=dict(id="expansion", edition="0.1.0", fields=types),
                rules=dict(edition="0.1.0", operations=operations),
                evidence={"sample": dict(status="policy", locator="invented", revision="1")},
                records=[row], coverage=dict(scope="Synthetic test only",
                                             limitations=["No admitted assertions"], exclusions={"rank": "No ranking"}))


def cases(m, d):
    yield [], [], False, ("unknown", "unknown", "unknown")
    yield m, [], False, ("unknown", "unknown", "partial")
    yield m, d[:-1], False, ("unknown", "unknown", "partial")
    yield m + d[-1:], d[:-1], False, ("eligible", "complete", "complete")
    yield m, d, False, ("ineligible", "failed", "failed")
    yield m[1:] + d[:1], [], False, ("unknown", "unknown", "partial")
    yield m[:-1] + d[:1], m[-1:], False, ("ineligible", "failed", "failed")
    yield m, d, True, ("ineligible", "failed", "cancelled")
    yield m + d, [], True, ("eligible", "complete", "cancelled")
    yield m + d, d[-1:], True, ("conflicting",)*3
    yield m + d, m[:1], False, ("conflicting",)*3
    yield m + d + ["other"], ["other"], False, ("eligible", "complete", "complete")
    for i in (254, 255, 256, 511):
        if i < len(m):
            yield m + d, [m[i]], False, ("conflicting",)*3
        if i < len(d):
            yield m + [d[i]], [], False, ("eligible", "complete", "complete")


class ExpansionTests(unittest.TestCase):
    def check_set(self, required, choices, probes):
        previous = None
        for step in (1, -1):
            doc = fixture(required[::step], choices[::step])
            rules = doc["rules"]
            if previous is not None:
                self.assertEqual(rules, previous)
            previous = rules
            engine = Engine(doc)
            for proved, failed, cancelled, expected in probes:
                for name, want in zip(("eligible", "complete", "assess"), expected):
                    args = dict(id="a"*32, proved=proved[::step], failed=failed[::step])
                    if name == "assess":
                        args["cancelled"] = cancelled
                    result = engine.run(name, **args)
                    self.assertEqual(result["value"], want)
                    self.assertEqual(result["status"], "unqualified")
                    self.assertEqual(result["explanation"], "Synthetic " + name)
                    self.assertTrue(result["trace"][0]["evidence"])
                    self.assertFalse(result["unknown"])

    def test_expansion(self):
        for size in (255, 256, 257, 1024):
            tokens = [f"fact-{i:04}" for i in range(size)]
            for pivot in (2, size - 2):
                with self.subTest(size=size, mandatory=pivot):
                    m, d = tokens[:pivot], tokens[pivot:]
                    self.check_set(m, d, list(cases(m, d)))
            self.check_set(tokens, [], [(tokens, [], False, ("eligible", "complete", "complete"))])
