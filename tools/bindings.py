"""Prepare review material and detect drift. This module cannot grant approval."""
from pathlib import Path
import sys

from commons_engine import Engine, digest, encode, read_package


def fingerprint(value):
    return digest(encode(value))


def inventory(document):
    """Bind material slots to canonical values and the precise evidence cited there."""
    Engine(document)
    slots = []

    def bind(path, value, keys):
        slots.append({"path": path, "sha256": fingerprint(value), "basis": sorted(keys)})

    for row in document["records"]:
        root = ["records", row["id"]]
        for name in ("label", "aliases"):
            bind(root + [name], row[name], row["evidence"])
        for name, fact in row["facts"].items():
            bind(root + ["facts", name], fact["value"], fact["evidence"])
        for link in row["links"]:
            bind(root + ["links", link["relation"], link["id"]], link, link["evidence"])
    for name, op in document["rules"]["operations"].items():
        bind(["operations", name], op, op["evidence"])
    return {"document_sha256": fingerprint(document), "evidence": {k: v.copy() for k, v in document["evidence"].items()},
            "slots": sorted(slots, key=lambda item: item["path"])}


def check_mapping(document, reviewed, *, expected_sha256, selected):
    """Compare to an external review pin after SCES and shared selection validation.

    selected contains (claim ID, integer revision) tuples from the checked report.
    Only exact affirmative support may back a factual value in this profile.
    """
    if fingerprint(reviewed) != expected_sha256 or inventory(document) != reviewed:
        raise ValueError("reviewed output mapping changed")
    refs = {(f"sces:claim/{key}", str(rev)) for key, rev in selected}
    for slot in reviewed["slots"]:
        for key in slot["basis"]:
            ref = reviewed["evidence"][key]
            path = slot["path"]
            sentinel = path[2:] == ["facts", "missingProof"]
            if sentinel and slot["sha256"] != fingerprint(None):
                raise ValueError("missing proof must remain unknown")
            if ref["status"] == "policy" and (path[0] == "operations" or sentinel):
                continue
            if ref["status"] != "supported":
                raise ValueError(f"unsupported factual basis at {slot['path']}")
            if (ref["locator"], ref["revision"]) not in refs:
                raise ValueError(f"unselected revision at {slot['path']}")


def impact(mapping, locator, revision):
    """Directly bound slots and a conservative replay set for a correction."""
    keys = {k for k, v in mapping["evidence"].items()
            if (v["locator"], v["revision"]) == (locator, revision)}
    direct = [s["path"] for s in mapping["slots"] if keys.intersection(s["basis"])]
    if not direct:
        raise ValueError("no direct binding in this edition")
    # An alias change can affect even an otherwise unrelated lookup.
    return {"direct": direct, "retest": sorted(s["path"][1] for s in mapping["slots"]
                                              if s["path"][0] == "operations")}


if __name__ == "__main__":
    Path(sys.argv[2]).write_bytes(encode(inventory(read_package(Path(sys.argv[1])))))
