"""Replay the TI-02 occupational assignment check without modifying the frozen reader."""
from collections import defaultdict
from csv import DictReader
from hashlib import sha256
from io import BytesIO, TextIOWrapper
from pathlib import Path
import json
import subprocess
import sys
from types import ModuleType
from unittest.mock import patch
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parents[1]
SOURCE = "51ded83f525de1e83fc8d4b61541fa9d27d2ca25"
# In order, onet31 and onet30 from sces/artifacts/ti02/{main,census-review}.jsonl.
ARCHIVES = (
    "34cc83255d3b112094f404470b2b122dee955261c56fed4a5fc7271ec3edb9cf",
    "55033fc68b4c13ec23e7f74dc6378660f6e854e75d55d6e333ae0a761d3987cd",
)


def archived(path):
    return subprocess.check_output(["git", "--no-replace-objects", "show", SOURCE + ":" + path],
                                   cwd=ROOT)


def reader():
    source = archived("tools/population.py")
    if sha256(source).hexdigest() != "25e8334dda73b87a028f9f5fb0b931b800490a68b28697aad1e7102a44ac84a0":
        raise ValueError("unreviewed census reader")
    module = ModuleType("population")
    exec(compile(source, "tools/population.py", "exec"), module.__dict__)
    return module


def expected(raw):
    """Read the three assignment keys by name independently of the production reader."""
    with ZipFile(BytesIO(raw)) as archive:
        name, = [x for x in archive.namelist() if x.endswith("/tasks_to_dwas.csv")]
        with archive.open(name) as data:
            rows = DictReader(TextIOWrapper(data, encoding="utf-8-sig", newline=""), strict=True)
            fields = ("O*NET-SOC Code", "Task ID", "DWA Element ID")
            if any(rows.fieldnames.count(k) != 1 for k in fields):
                raise ValueError("assignment key header")
            edges = set()
            for row in rows:
                edge = tuple(row[k] for k in fields)
                if not all(edge) or edge in edges:
                    raise ValueError("empty or duplicate assignment")
                edges.add(edge)
            return edges


def check(population, current, previous):
    """Observe the exact two detail joins during contrast. Never emit member data."""
    joins = []

    def observe(factory):
        table = defaultdict(factory)
        if factory is set:
            joins.append(table)
        return table

    with patch.object(population, "defaultdict", observe):
        profiles, summary = population.contrast(BytesIO(current), BytesIO(previous))
    if len(joins) != 2:
        raise ValueError("expected one observed detail join per edition")
    current_edges, prior_edges = expected(current), expected(previous)
    for name, actual, reference in (("current", joins[0], current_edges),
                                    ("previous", joins[1], prior_edges)):
        joined = {(job, task, detail) for detail, members in actual.items() for job, task in members}
        if joined != reference:
            raise ValueError(f"{name} census disagrees with CSV assignments")
    if current_edges != prior_edges:
        raise ValueError("assignments differ between editions")
    return profiles, summary


def replay(current, previous):
    if (sha256(current).hexdigest(), sha256(previous).hexdigest()) != ARCHIVES:
        raise ValueError("wrong archive, order or edition")
    profiles, summary = check(reader(), current, previous)
    recorded = json.loads(archived("research/ti02/census.json"))
    del recorded["byGroup"]  # This comparison does not recompute the ordered curve.
    if summary != recorded:
        raise ValueError("census summary changed")
    cells = json.loads(archived("registry/coverage/current.json"))["cells"]
    inventory, = [cell for cell in cells if cell["family"] == "inventory"]
    projected = {"frame-" + key.lower().replace(".", "-") + "@1": rows
                 for key, rows in profiles.items()}
    if len(projected) != len(profiles) or set(projected) != set(inventory["claims"]):
        raise ValueError("inventory selection changed")
    for ref, rows in projected.items():
        name, revision = ref.split("@")
        claim = json.loads(archived(f"sces/records/claim/{name}--{revision}.json"))
        if rows != json.loads(claim["value"]):
            raise ValueError("inventory projection changed at " + ref)
    return summary["associations"], sum(map(len, profiles.values()))


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Supply the 31.1 and 31.0 CSV archives in that order.")
    try:
        count, rows = replay(*(Path(arg).read_bytes() for arg in sys.argv[1:]))
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as exc:
        raise SystemExit(f"Replay failed ({type(exc).__name__}). Check inputs and Git history.") from None
    print(f"Both joins match. {count} assignments agree across editions. "
          f"{rows} profiles match the historical claims.")
