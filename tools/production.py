"""Compile the reviewed claim selection into an offline Commons Engine product."""
from collections import Counter, defaultdict
from graphlib import TopologicalSorter
from pathlib import Path
import subprocess
import sys

from commons_engine import Engine, encode, package_bytes, parse
from jsonschema import Draft202012Validator

from tools.bindings import inventory
from tools.build import eq, operations

ROOT = Path(__file__).resolve().parents[1]
PREDICATES = set("intent responsibility information success exception method".split())
FIELDS = {
    "string": "kind state unit outcome initiator accountable trigger authority object output history scope",
    "strings": "inputs preconditions optional criteria blockers remedies harms methods parts",
    "boolean": "missingProof",
}
TYPES = {k: t for t, names in FIELDS.items() for k in names.split()}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read(path):
    return parse((ROOT / path).read_bytes())


def validator(name):
    schema = read(f"schemas/domain/{name}.json")
    Draft202012Validator.check_schema(schema)
    return Draft202012Validator(schema)


def load_registry():
    rows = {}
    validate = validator("identity").validate
    graph = TopologicalSorter()
    for path in sorted((ROOT / "registry/entities").rglob("*.json")):
        row = read(path)
        validate(row)
        key = row["id"]
        require(key not in rows and path.relative_to(ROOT).as_posix() ==
                f"registry/entities/{key[:2]}/{key}.json", "duplicate or relocated identity")
        rows[key] = row
        lineage = row["lineage"]
        if lineage:
            require(row["state"] == "retired" and len(lineage) == 1, "ambiguous lineage")
            for name, targets in lineage.items():
                require(targets and (len(targets) > 1) == (name == "splitInto"), "invalid successors")
        graph.add(key, *row["requires"], *row["alternative"],
                  *(target for group in lineage.values() for target in group))
    graph.prepare()
    for key, row in rows.items():
        for rel, kind in [("requires", "subgoal"), ("alternative", "method")]:
            for target in row[rel]:
                require(target in rows and rows[target]["kind"] == kind and
                        (row["state"] != "active" or rows[target]["state"] == "active"),
                        f"{key}: invalid {rel} target")
        require(all(t in rows for group in row["lineage"].values() for t in group), "missing successor")
    return rows


def check_coverage(rows, selected):
    coverage = read("registry/coverage/current.json")
    validator("coverage").validate(coverage)
    snapshot = f"registry/coverage/snapshots/{coverage['cutoff'][:10]}.json"
    require(read(snapshot) == coverage, "coverage snapshot mismatch")
    validate = validator("candidate").validate
    counts = Counter()
    admitted = set()
    for path in (ROOT / "registry/candidates").rglob("*.json"):
        lead = read(path)
        validate(lead)
        require(path == ROOT / "registry/candidates" / (lead["id"] + ".json"), "candidate path")
        require(set(lead["targets"]) <= rows.keys(), "missing candidate target")
        counts[lead["disposition"]] += 1
        if lead["disposition"] == "admitted":
            admitted.update(lead["targets"])
    require(counts == coverage["dispositions"] and admitted == rows.keys(), "unreconciled inventory")
    expected = {(f, p) for f in coverage["families"] for p in PREDICATES}
    seen = set()
    for cell in coverage["cells"]:
        expected.remove((cell["family"], cell["predicate"]))
        require(cell["status"] == "reviewed" and cell["claims"], "unfinished research cell")
        for key in cell["claims"]:
            require(selected[key]["predicate"] == cell["predicate"] and key not in seen, "cell binding")
            seen.add(key)
    require(not expected and seen == selected.keys(), "incomplete depth assessment")


def project(row, selected, rows):
    key = row["id"]
    basis = row["bindings"]
    groups = defaultdict(list)
    for ref in basis:
        groups[selected[ref]["predicate"]].append(ref)
    require(set(groups) == PREDICATES, f"incomplete profile {key}")
    values = {}
    facts = {}
    for pred, refs in groups.items():
        for ref in refs:
            values[ref] = parse(selected[ref]["value"].encode())
        if row["kind"] != "subgoal":
            require(len(refs) == 1, "mixed profiles")
            for name, value in values[refs[0]].items():
                facts[name] = dict(value=value, evidence=refs)
    if row["kind"] != "subgoal":
        require(len({selected[b]["subject"] for b in basis}) == 1, "subject mismatch")
    links = []
    for rel, field in [("requires", "parts"), ("alternative", "methods")]:
        if row["kind"] == "task":
            require(sorted(rows[t]["part"] for t in row[rel]) == sorted(facts[field]["value"]),
                    "incomplete decomposition")
        for t in row[rel]:
            require(set(basis) <= set(rows[t]["bindings"]), "unbound component")
            links.append(dict(relation=rel, id=t, evidence=groups["method"]))
    for rel, targets in row["lineage"].items():
        links.extend(dict(relation=rel, id=t, evidence=basis) for t in targets)
    if row["kind"] == "task":
        label = facts.pop("label")["value"]
        aliases = facts.pop("aliases")["value"]
        require(not row["part"], "unexpected component")
    else:
        label, aliases = row["part"], []
        field = "parts" if row["kind"] == "subgoal" else "methods"
        require(all(label in values[r][field] for r in groups["method"]), "unbound name")
        facts.pop("label", None)
        facts.pop("aliases", None)
    if row["kind"] == "subgoal":
        # A shared prerequisite has no independent task-level proof contract.
        facts = {k: dict(value=None, evidence=basis) for k in TYPES}
    for name, value in [("kind", row["kind"]), ("state", row["state"]),
                        ("scope", " / ".join(sorted({selected[b]["scope"]["edition"] for b in basis})))]:
        facts[name] = dict(value=value, evidence=basis)
    facts["missingProof"] = dict(value=None, evidence=["policy"])
    return dict(id=key, label=label, aliases=aliases, links=links, facts=facts, evidence=basis)


def compile_product():
    publication = read("sces/publication.json")
    release = publication["release"]
    report = read(f"sces/releases/{release}/qualification.json")
    require(not report["synthetic"] and report["repository"] == "software-commons/task-index"
            and all(report[k] == v for k, v in publication.items()), "wrong selection")
    require(not (ROOT / "sces/advisories" / (release + ".json")).exists(), "withdrawn")
    selected = {}
    ledger = {"policy": dict(status="policy", locator="TI-01/decision-policy", revision="1")}
    for ref in report["claims"]:
        name = ref["id"]
        rev = str(ref["revision"])
        key = name + "@" + rev
        require(key not in selected, "duplicate claim")
        selected[key] = read(f"sces/records/claim/{name}--{rev}.json")
        ledger[key] = dict(status="supported", locator="sces:claim/" + name, revision=rev)
    rows = load_registry()
    require({b for r in rows.values() for b in r["bindings"]} == selected.keys(), "selection mismatch")
    check_coverage(rows, selected)
    records = [project(row, selected, rows) for row in rows.values()]
    criteria = sorted({v for r in records for v in (r["facts"]["criteria"]["value"] or [])})
    ops = operations(criteria)
    for name, op in ops.items():
        op["evidence"] = ["policy"]
        if name in ("complete", "assess"):
            op["evidence"] += sorted(k for k, c in selected.items() if c["predicate"] == "success")
            fallback = {"field": "missingProof"} if name == "complete" else {"const": "unknown"}
            op["expression"] = {"if": [eq("kind", "task"), op["expression"], fallback]}
            op["explanation"] += " Evaluate the task ID with scoped facts. Components alone cannot certify it."
    # The engine evaluates every conjunct. Skip out-of-scope rows before
    # reading nullable subgoal fields, or a known exclusion taints the result.
    select = ops["select"]
    select["expression"] = {"if": [eq("kind", "task"), select["expression"], {"const": False}]}
    ops["compare"]["fields"].extend(["scope", "kind", "methods", "blockers", "remedies"])
    doc = dict(contract="software-commons/1.0", dataset=report["dataset"], edition=report["dataset_version"],
               source=report["source_commit"], requires=sorted({op["kind"] for op in ops.values()}),
               schema=dict(id="task-profile", edition=report["schema_version"], fields=TYPES),
               rules=dict(edition="1.0.0", operations=ops), evidence=ledger, records=records,
               coverage=dict(scope=report["scope"], limitations=report["limitations"],
                             exclusions=dict(rank="No measured cost or preference evidence",
                                             compose="No ordered workflow or document generation")))
    Engine(doc)
    return doc


def frozen(source):
    paths = ["registry", "schemas/domain", "research", "tools/production.py", "tools/build.py",
             "tools/bindings.py", "examples/client.py"]
    subprocess.run(["git", "diff", "--exit-code", source, "--", *paths], cwd=ROOT, check=True)
    extra = subprocess.check_output(["git", "ls-files", "--others", "--", *paths], cwd=ROOT)
    require(not extra, "untracked source inputs")


if __name__ == "__main__":
    product = compile_product()
    frozen(product["source"])
    files = {"knowledge/knowledge.json": encode(product), "knowledge/mapping.json": encode(inventory(product))}
    if sys.argv[1:] == ["--write"]:
        for path, data in files.items():
            (ROOT / path).parent.mkdir(exist_ok=True)
            (ROOT / path).write_bytes(data)
    else:
        for path, data in files.items():
            require((ROOT / path).read_bytes() == data, f"drift in {path}")
        if len(sys.argv) == 2:
            Path(sys.argv[1]).write_bytes(package_bytes(product))
