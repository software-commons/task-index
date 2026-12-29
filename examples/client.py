"""Offline Task Index example. Only the shared reader is required."""
import json
import sys

from commons_engine import Engine


def gaps(facts, mandatory, choice, proved, failed):
    required = set(facts[mandatory]["value"])
    options = set(facts[choice]["value"])
    relevant = required | options
    return {
        "required": sorted(required),
        "missing": sorted(required - proved - failed),
        "failed": sorted(required & failed),
        "conflicting": sorted(relevant & proved & failed),
        "one_of": {
            "satisfied": sorted(options & (proved - failed)),
            "failed": sorted(options & failed),
            "missing": sorted(options - proved - failed),
        },
    }


def attempt(engine, method_id, attempt_id, *, proved, failed, cancelled):
    """Join three independent decisions on one stable method and caller snapshot."""
    if not isinstance(attempt_id, str) or not attempt_id.strip():
        raise ValueError("A nonblank attempt ID is required")
    inspection = engine.run("inspect", id=method_id)
    method = inspection["value"]
    facts = method["facts"]
    if method["id"] != method_id or facts["kind"]["value"] != "method":
        raise ValueError("An exact method ID is required")
    args = dict(id=method_id, proved=proved, failed=failed)
    answers = {"inspect": inspection,
               "eligible": engine.run("eligible", **args),
               "complete": engine.run("complete", **args),
               "assess": engine.run("assess", cancelled=cancelled, **args)}
    values = {k: answers[k]["value"] for k in ("eligible", "complete", "assess")}
    statuses = {k: a["status"] for k, a in answers.items()}
    known = all(s in ("qualified", "unqualified") for s in statuses.values())
    yes, no = set(proved), set(failed)
    return {
        "attempt": attempt_id, "id": method_id, "label": method["label"],
        "identity": inspection["identity"], "scope": facts["scope"]["value"],
        "statuses": statuses, "evidence": method["evidence"],
        "observations": {"proved": proved, "failed": failed}, "cancelled": cancelled,
        **values,
        "eligibility_requirements": gaps(facts, "preconditions", "options", yes, no),
        "outcome_requirements": gaps(facts, "criteria", "anyProof", yes, no),
        "eligibleCompleted": known and values == {
            "eligible": "eligible", "complete": "complete", "assess": "complete"},
        "notice": "Caller observations only. This result grants no permission or approval.",
    }


def approval_examples(engine):
    method_id = engine.run("inspect", id="Privileged manual approval")["value"]["id"]
    observed = ["workflow in use", "force approval enabled",
                "manually approved status", "force approval applied"]
    privilege = ["force approval privilege held"]
    for name, positive, negative, cancelled in (
        ("unknown", [], [], False), ("denied", [], privilege, False),
        ("contradictory", privilege, privilege, False),
        ("supplied", privilege, [], False), ("cancelled", privilege, [], True),
    ):
        yield attempt(engine, method_id, "example-" + name, proved=observed + positive,
                      failed=negative, cancelled=cancelled)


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
        if selection["identity"]["edition"] in {"1.0.1", "1.0.2"}:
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
    editions["task-index", "1.0.2"] = editions["task-index", "1.0.1"]
    identity = index.describe()
    cases = editions.get((identity["dataset"], identity["edition"]))
    if not cases:
        raise SystemExit("Unexpected Task Index edition")
    for case in cases:
        print(json.dumps(scenario(index, *case), indent=2))
    if identity["dataset"] == "task-index":
        for event in approval_examples(index):
            print(json.dumps(event, indent=2))
