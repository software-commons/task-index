"""Compile only the synthetic development inventory. All evaluation belongs to Commons Engine."""
from graphlib import TopologicalSorter
from pathlib import Path
import sys

from commons_engine import Engine, digest, encode, package_bytes, parse
from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = ROOT / "schemas/domain/entity.json"
FIXTURES = ROOT / "tests/fixtures"
LINEAGE = {"splitInto", "mergedInto", "replacedBy"}


def load(root):
    schema = parse(SCHEMA.read_bytes())
    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(schema)
    rows = {}
    for path in sorted((root / "entities").rglob("*.json")):
        row = parse(path.read_bytes())
        validator.validate(row)
        key = row["id"]
        if key in rows or path.relative_to(root).as_posix() != f"entities/{key[:2]}/{key}.json":
            raise ValueError(f"duplicate or misplaced identity {key}")
        rows[key] = row
    graph = TopologicalSorter()
    for key, row in rows.items():
        links = row["links"]
        lineage = LINEAGE.intersection(links)
        if len(lineage) > 1 or (lineage and row["state"] != "retired"):
            raise ValueError("ambiguous lineage or active predecessor")
        for relation, targets in links.items():
            if relation in LINEAGE and ((len(targets) > 1) != (relation == "splitInto")):
                raise ValueError("invalid lineage cardinality")
            for target in targets:
                if target not in rows:
                    raise ValueError(f"missing target {target}")
                if row["state"] == "active" and rows[target]["state"] != "active":
                    raise ValueError("active link to retired entity")
                if relation == "alternative":
                    method = rows[target]
                    if method["kind"] != "method" or any(
                        row[k] != method[k] for k in ("object", "outcome", "criteria", "unit")
                    ):
                        raise ValueError("incompatible method")
                graph.add(key, target)
    graph.prepare()
    return rows


def op(kind, explanation, **args):
    return dict(kind=kind, explanation=explanation, evidence=["design"], **args)


def eq(field, value):
    return {"eq": [{"field": field}, {"const": value}]}


def operations(criteria):
    active = eq("state", "active")
    required = []
    failures = []
    progress = []
    for name in criteria:
        token = {"const": name}
        needed = {"contains": [{"field": "criteria"}, token]}
        progress.append({"all": [needed, {"contains": [{"input": "proved"}, token]}]})
        failures.append({"all": [needed, {"contains": [{"input": "failed"}, token]}]})
        required.append({"any": [{"not": [needed]}, {"contains": [{"input": "proved"}, token]}]})
    # Only read the unknown field when no decisive outcome is available.
    result = {"if": [{"all": required}, {"const": True}, {"field": "missingProof"}]}
    result = {"if": [{"any": failures}, {"const": False}, result]}
    result = {"if": [active, result, {"field": "missingProof"}]}
    assessment = {"if": [{"any": progress}, {"const": "partial"}, {"const": "unknown"}]}
    assessment = {"if": [{"all": required}, {"const": "complete"}, assessment]}
    assessment = {"if": [{"any": failures}, {"const": "failed"}, assessment]}
    assessment = {"if": [{"input": "cancelled"}, {"const": "cancelled"}, assessment]}
    assessment = {"if": [active, assessment, {"const": "retired"}]}
    return {
        "assess": op("rule", "Retirement and cancellation override proof. Failed requirements precede partial or complete evidence.",
                     inputs={"proved": "strings", "failed": "strings", "cancelled": "boolean"},
                     output="string", expression=assessment),
        "inspect": op("get", "Read the original profile, including blockers and remedies."),
        "find": op("search", "Find all matching names including historical identities."),
        "select": op("filter", "Match active tasks by exact intended outcome and business object.",
                     inputs={"result": "string", "object": "string"},
                     expression={"all": [active, eq("kind", "task"),
                                         {"eq": [{"field": "outcome"}, {"input": "result"}]},
                                         {"eq": [{"field": "object"}, {"input": "object"}]}]}),
        "compare": op("compare", "Compare individual conditions. Output agreement alone is insufficient.",
                      fields=["object", "unit", "preconditions", "initiator", "accountable",
                              "authority", "inputs", "output", "outcome", "criteria", "state"]),
        "components": op("dependencies", "Required closure only. Enumeration does not mandate execution order.",
                         relation="requires"),
        "alternatives": op("traverse", "Inspect possible methods without implying a preference.",
                           relation="alternative"),
        "complete": op("rule", "A failed criterion vetoes success. All criteria need proof. Missing proof or retirement leaves completion unresolved.",
                       inputs={"proved": "strings", "failed": "strings"}, output="boolean", expression=result),
    }


def build(root=FIXTURES):
    rows = load(root)
    schema = parse(SCHEMA.read_bytes())
    fields = {k: "strings" if v.get("type") == "array" else "string"
              for k, v in schema["properties"].items() if k not in {"label", "aliases", "id", "links"}}
    ops = operations(sorted({name for row in rows.values() for name in row["criteria"]}))
    records = []
    ledger = {"design": dict(status="policy", locator="synthetic/rules", revision=digest(encode(ops)))}
    files = {"entity.schema.json": encode(schema)}
    for key, row in sorted(rows.items()):
        path = f"entities/{key[:2]}/{key}.json"
        files[path] = encode(row)
        ledger[key] = dict(status="provisional", locator=path, revision=digest(files[path]))
        facts = {k: dict(value=row[k], evidence=[key]) for k in fields}
        facts["missingProof"] = dict(value=None, evidence=["design"])
        links = [dict(relation=r, id=t, evidence=[key]) for r, targets in sorted(row["links"].items())
                 for t in sorted(targets)]
        records.append(dict(id=key, label=row["label"], aliases=row["aliases"], facts=facts,
                            links=links, evidence=[key]))
    fields["missingProof"] = "boolean"
    attachments = {name: digest(data) for name, data in files.items()}
    doc = dict(contract="software-commons/1.0", dataset="task-index-synthetic", edition="0.1.0",
               source=digest(encode(attachments)), attachments=attachments,
               schema=dict(id="task-profile", edition="0.1.0", fields=fields),
               rules=dict(edition="0.1.0", operations=ops), requires=sorted({v["kind"] for v in ops.values()}),
               coverage=dict(scope="Invented training cases only", limitations=["No qualified claims or real decisions"],
                             exclusions={"rank": "No cost or safety evidence", "compose": "No workflow execution"}),
               evidence=ledger, records=records)
    Engine(doc)
    return package_bytes(doc, files)


if __name__ == "__main__":
    Path(sys.argv[1]).write_bytes(build())
