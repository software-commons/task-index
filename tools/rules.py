"""Compile evidence predicates. Execution stays in Commons Engine."""
from tools.build import eq, op, operations


def literal(x):
    return {"const": x}


def choose(test, value, fallback):
    return {"if": [test, literal(value), fallback]}


def bounded(operator, operands):
    """Group associative three-valued all/any without changing evaluation order."""
    if not operands:
        return literal(operator == "all")
    width = 256
    while len(operands) > width:
        operands = [{operator: operands[i:i + width]}
                    for i in range(0, len(operands), width)]
    return {operator: operands}


def decide(records, eligibility, assessment):
    required, choice = ("preconditions", "options") if eligibility else ("criteria", "anyProof")
    success, negative = ("eligible", "ineligible") if eligibility else ("complete", "failed")
    met, denied, conflict, progress = [], [], [], []
    for field in (required, choice):
        options, refused = [], []
        for word in sorted({w for row in records for w in row["facts"][field]["value"]}):
            needed = {"contains": [{"field": field}, literal(word)]}
            positive = {"contains": [{"input": "proved"}, literal(word)]}
            failed = {"contains": [{"input": "failed"}, literal(word)]}
            conflict.append({"all": [needed, positive, failed]})
            progress.append({"all": [needed, positive]})
            if field == required:
                met.append({"any": [{"not": [needed]}, positive]})
                denied.append({"all": [needed, failed]})
            else:
                options.append({"all": [needed, positive]})
                refused.append({"any": [{"not": [needed]}, failed]})
        if options:
            empty = eq(choice, [])
            met.append({"any": [empty, bounded("any", options)]})
            denied.append({"all": [{"not": [empty]}, bounded("all", refused)]})
    result = literal("unknown")
    if assessment:
        result = choose(bounded("any", progress), "partial", result)
    result = choose(bounded("all", met), success, result)
    result = choose(bounded("any", denied), negative, result)
    if assessment:
        result = choose({"input": "cancelled"}, "cancelled", result)
    result = choose(bounded("any", conflict), "conflicting", result)
    kinds = ["method"] if eligibility else ["task", "method"]
    applies = {"any": [eq("kind", k) for k in kinds]}
    result = choose({"not": [applies]}, "inapplicable", result)
    return choose({"not": [eq("state", "active")]}, "retired", result)


def rules(records, selected, fields):
    result = operations(["development"])
    result["inspect"]["explanation"] = "Check kind, scope and unasserted columns before using facts."
    result["compare"]["fields"] = sorted(fields)
    result["compare"]["explanation"] = (
        "Equal empty columns imply no factual equivalence. Check unasserted, scope and kind.")
    for name in ("eligible", "complete", "assess"):
        eligibility = name == "eligible"
        inputs = {"proved": "strings", "failed": "strings"}
        if name == "assess":
            inputs["cancelled"] = "boolean"
        subject = ("method preconditions and one option where present" if eligibility else
                   "task or method criteria and one anyProof where present")
        result[name] = op("rule", "Evaluate " + subject + " for one scoped attempt. "
                          "Contradictions take precedence, then cancellation where supplied, "
                          "then explicit failure. Missing proof cannot certify success.",
                          inputs=inputs, output="string",
                          expression=decide(records, eligibility, name == "assess"))
    result["discover"] = op("filter", "Case-insensitive inventory fragment in activity, key, "
                            "label and examples. Empty query lists inventory IDs.",
                            inputs={"query": "string"},
                            expression={"all": [eq("state", "active"), eq("kind", "intent"),
                                        {"contains": [{"lower": [{"field": "description"}]},
                                                      {"lower": [{"input": "query"}]}]}]})
    for name, definition in result.items():
        definition["evidence"] = ["policy"]
        if name in ("complete", "eligible", "assess"):
            predicate = "responsibility" if name == "eligible" else "success"
            definition["evidence"] += sorted(k for k, c in selected.items() if c["predicate"] == predicate)
    return result
