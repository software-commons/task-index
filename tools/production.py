"""Compile the reviewed claim selection into an offline Commons Engine product."""
from collections import Counter, defaultdict
from graphlib import TopologicalSorter
from pathlib import Path
import subprocess
import sys

from commons_engine import Engine, encode, package_bytes, parse
from jsonschema import Draft202012Validator

from tools.bindings import inventory
from tools.rules import rules

ROOT = Path(__file__).resolve().parents[1]
PREDICATES = set("intent responsibility information success exception method".split())
FIELDS = {
    "string": "kind state unit outcome initiator accountable trigger authority object output scope "
              "domain form sourceKey activity description decomposition",
    "strings": "inputs preconditions optional criteria blockers remedies harms methods parts parents "
               "options anyProof patterns examples groups unasserted",
    "integer": "occupationCount taskCount",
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
    snapshot = f"registry/coverage/snapshots/ti-03.json"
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
    expected = {(f, p) for f in coverage["families"] for p in ({"intent"} if f == "inventory" else PREDICATES)}
    seen = set()
    for cell in coverage["cells"]:
        expected.remove((cell["family"], cell["predicate"]))
        require(cell["status"] == "reviewed" and cell["claims"], "unfinished research cell")
        for key in cell["claims"]:
            require(selected[key]["predicate"] == cell["predicate"] and key not in seen, "cell binding")
            seen.add(key)
    require(not expected and seen == selected.keys(), "incomplete depth assessment")


def project(row, selected, rows, parents):
    key, basis, kind = row["id"], row["bindings"], row["kind"]
    facts = {}
    links = []

    def add(name, value, refs=basis):
        require(name in TYPES, f"unexpected projection {name}")
        facts[name] = dict(value=value, evidence=refs)

    add("kind", kind)
    add("state", row["state"])
    add("scope", " / ".join(sorted({selected[b]["scope"]["edition"] for b in basis})))
    add("parents", sorted(parents[key]))
    label, aliases = row["part"], []
    if kind == "intent":
        require(len(basis) == 1 and basis[0].startswith("frame-"), "mixed activity")
        item, = [v for v in parse(selected[basis[0]]["value"].encode()) if v["sourceKey"] == label]
        label = item.pop("label")
        add("description", " ".join([label, item["sourceKey"], item["activity"], *item["examples"]]))
        for name, value in item.items():
            add(name, value)
    else:
        groups = defaultdict(list)
        values = {}
        for ref in basis:
            groups[selected[ref]["predicate"]].append(ref)
            values[ref] = parse(selected[ref]["value"].encode())
        require(set(groups) == PREDICATES, f"incomplete profile {key}")
        if kind == "subgoal":
            require(parents[key] and all(
                label in values[r]["shared"]["parts"] or
                any(label in path.get("localParts", []) for path in values[r]["routes"])
                for r in groups["method"]), "unbound component")
        else:
            require(len(basis) == len(PREDICATES) and
                    len({selected[b]["subject"] for b in basis}) == 1, "mixed procedure")
            methods = values[groups["method"][0]]["shared"]["methods"]
            route = methods.index(label) if kind == "method" else None
            require((route is None and not label) or
                    (route is not None and len(parents[key]) == 1), "unexpected parent")
            for pred, refs in groups.items():
                data = values[refs[0]]
                require(len(data["routes"]) == len(methods), "misaligned routes")
                for name, value in data["shared"].items():
                    if name in {"label", "aliases", "methods", "parts"}:
                        continue
                    if name == "criteria" and route is not None:
                        value = value + data["routes"][route][name]
                    add(name, value, refs)
                if route is not None:
                    for name, value in data["routes"][route].items():
                        if name == "localParts":
                            continue  # Validated as identity links below.
                        if name == "localDecomposition":
                            add("decomposition", value, refs)
                        elif name == "anyCondition":
                            add("options", value + data["routes"][route]["anyChange"], refs)
                        elif name not in {"label", "aliases", "criteria", "anyChange"}:
                            add(name, value, refs)
            intent = values[groups["intent"][0]]
            if route is None:
                label = intent["shared"]["label"]
                aliases = intent["shared"]["aliases"]
            else:
                require(intent["routes"][route]["label"] == label, "wrong procedure")
                aliases = intent["routes"][route]["aliases"]
                add("output", " + ".join(facts["criteria"]["value"]), groups["success"])
            if route is None:
                add("output", facts["outcome"]["value"], groups["intent"])
            for rel, field in [("requires", "parts"), ("alternative", "methods")]:
                structure = values[groups["method"][0]]
                if route is None:
                    expected = structure["shared"][field]
                elif rel == "requires":
                    expected = structure["routes"][route].get("localParts", [])
                else:
                    expected = []
                require(sorted(rows[t]["part"] for t in row[rel]) == sorted(expected),
                        "missing or misplaced component")
                add(field, sorted(row[rel]), groups["method"])
                for target in row[rel]:
                    require(set(basis) <= set(rows[target]["bindings"]), "unbound component")
                    links.append(dict(relation=rel, id=target, evidence=groups["method"]))
    for rel, targets in row["lineage"].items():
        links.extend(dict(relation=rel, id=t, evidence=basis) for t in targets)
    # Closed record layout. Empty columns are explicitly identified, never proof.
    add("unasserted", sorted(name for name in TYPES if name != "unasserted"
                             and (name not in facts or not facts[name]["value"])))
    for name, field_type in TYPES.items():
        if name not in facts:
            add(name, {"string": "", "strings": [], "integer": 0}[field_type])
    return dict(id=key, label=label, aliases=aliases, links=links, facts=facts, evidence=basis)
def compile_product():
    publication = read("sces/publication.json")
    release = publication["release"]
    report = read(f"sces/releases/{release}/qualification.json")
    require(not report["synthetic"] and report["repository"] == "software-commons/task-index"
            and all(report[k] == v for k, v in publication.items()), "wrong selection")
    require(not (ROOT / "sces/advisories" / (release + ".json")).exists(), "withdrawn")
    selected = {}
    ledger = {"policy": dict(status="policy", locator="TI-03/decision-policy", revision="3")}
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
    parents = defaultdict(set)
    for key, row in rows.items():
        for link in row["requires"] + row["alternative"]:
            parents[link].add(key)
    records = [project(row, selected, rows, parents) for row in rows.values()]
    names = set()
    for record in records:
        for term in [record["id"], record["label"], *record["aliases"]]:
            require(term.casefold() not in names, "ambiguous identifier " + term)
            names.add(term.casefold())
    ops = rules(records, selected, TYPES)
    doc = dict(contract="software-commons/1.0", dataset=report["dataset"], edition=report["dataset_version"],
               source=report["source_commit"], requires=sorted({op["kind"] for op in ops.values()}),
               schema=dict(id="task-profile", edition=report["schema_version"], fields=TYPES),
               rules=dict(edition="2.1.0", operations=ops), evidence=ledger, records=records,
               coverage=dict(scope=report["scope"], limitations=report["limitations"],
                             exclusions=dict(rank="No measured cost or preference evidence",
                                             compose="No ordered workflow or document generation")))
    Engine(doc)
    return doc


def frozen(source):
    paths = ["registry", "schemas/domain", "research", "tools/production.py", "tools/build.py",
             "tools/bindings.py", "tools/rules.py", "tools/population.py", "examples/client.py"]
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
