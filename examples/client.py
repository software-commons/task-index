"""Offline Task Index example. Only the shared reader is required."""
import json
import sys

from commons_engine import Engine


def scenario(engine, result, business_object, other):
    selection = engine.run("select", result=result, object=business_object)
    key, = selection["value"]["matched"]
    inspect = engine.run("inspect", id=key)
    profile = inspect["value"]
    alternatives = engine.run("alternatives", id=key)
    comparison = engine.run("compare", left=key, right=other)
    methods = []
    for item in alternatives["value"]:
        target = item["link"]["id"]
        method = engine.run("inspect", id=target)
        row = dict(id=target, label=item["label"], status=method["status"])
        if selection["identity"]["edition"] == "1.0.1":
            facts = method["value"]["facts"]
            row.update({k: facts[k]["value"] for k in
                        ("preconditions", "options", "criteria", "anyProof", "unasserted")})
            decision = engine.run("eligible", id=target, proved=[], failed=[])
            row.update(eligibility=decision["value"], evaluation_status=decision["status"])
        methods.append(row)
    return {
        "identity": selection["identity"],
        "task": {"id": key, "label": profile["label"], "unit": profile["facts"]["unit"]["value"]},
        "alternatives": methods,
        "comparison": {"left": key, "right": engine.run("inspect", id=other)["value"]["id"],
                       "criteria": comparison["value"]["criteria"]},
        "statuses": {"selection": selection["status"], "inspection": inspect["status"],
                     "alternatives": alternatives["status"], "comparison": comparison["status"]},
    }


if __name__ == "__main__":
    index = Engine.open(sys.argv[1])
    editions = {
        ("task-index-synthetic", "0.1.0"): [
            ("invoice reconciled", "invoice", "Approve invoice"),
            ("checks passed", "revision", "Build revision")],
        ("task-index", "1.0.1"): [
            ("receipt match recorded", "invoice", "Record manual invoice approval"),
            ("selected tests passed", "project", "Build a project")],
    }
    identity = index.describe()
    cases = editions.get((identity["dataset"], identity["edition"]))
    if not cases:
        raise SystemExit("Unexpected Task Index edition")
    for case in cases:
        print(json.dumps(scenario(index, *case), indent=2))
