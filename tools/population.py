"""Reconstruct the occupational intent frame from two USDOL public CSV archives."""
from collections import defaultdict
from csv import reader
from io import TextIOWrapper
from zipfile import ZipFile


def tables(path):
    with ZipFile(path) as archive:
        def table(name):
            member, = [p for p in archive.namelist() if p.endswith("/" + name + ".csv")]
            with archive.open(member) as stream:
                rows = reader(TextIOWrapper(stream, encoding="utf-8-sig", newline=""))
                next(rows)
                return list(rows)
        return table("task_statements"), table("tasks_to_dwas"), table("gwas_to_iwas_to_dwas")


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate publisher key {key}")
        result[key] = value
    return result


def census(path):
    tasks, links, hierarchy = tables(path)
    statements = unique(((r[0], r[2]), r[3]) for r in tasks)
    by_detail = unique((r[4], r) for r in hierarchy)
    associations = unique(((r[0], r[2], r[4]), (r[3], r[5])) for r in links)
    linked = defaultdict(set)
    for (job, task, detail), (title, description) in associations.items():
        if statements[job, task] != title or by_detail[detail][5] != description:
            raise ValueError("conflicting task or activity text")
        linked[detail].add((job, task))
    if set().union(*linked.values()) != set(statements):
        raise ValueError("unmapped task statements")

    levels = defaultdict(list)
    for general, family, intermediate, intent, detail, description in hierarchy:
        levels[general, family, intermediate, intent].append((detail, description))
    result = defaultdict(list)
    for (general, family, intermediate, intent), children in sorted(levels.items()):
        jobs = set().union(*(linked[key] for key, _ in children))
        result[general].append({
            "label": intent, "sourceKey": intermediate, "activity": family,
            "examples": [text for key, text in sorted(children) if linked[key]],
            "groups": sorted({code[:2] for code, _ in jobs}),
            "taskCount": len(jobs), "occupationCount": len({code for code, _ in jobs}),
        })
    return dict(result), {
        "statements": len(statements), "associations": len(associations),
        "occupations": len({k[0] for k in statements}), "groups": len({k[0][:2] for k in statements}),
        "general": len(result), "intermediate": len(levels), "detailed": len(hierarchy),
        "unlinked": sorted(k for k in by_detail if not linked[k]),
    }


def contrast(current, previous):
    data, summary = census(current)
    old, prior = census(previous)
    def keyed(path):
        return {(r[0], r[2]): r[3] for r in tables(path)[0]}
    a, b = keyed(current), keyed(previous)
    summary.update(previous=prior, unchangedProfiles=data == old,
                   changedText=sorted(f"{job}/{key}" for job, key in a.keys() & b.keys()
                                      if a[job, key] != b[job, key]),
                   added=len(a.keys() - b.keys()), removed=len(b.keys() - a.keys()))
    return data, summary
