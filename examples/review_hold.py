"""Preview one TI-03 attempt under caller-supplied evidence holds.

Run python -m examples.review_hold knowledge attempt.json holds.json
from the full checkout. See examples/README.md for both input formats.
"""
import argparse
from pathlib import Path
import sys

from commons_engine import Engine, digest, encode, parse, read_package

from .snapshot import DOCUMENT


def _trace(answer):
    # This exact candidate has one local ledger and no approval. A categorical
    # "unknown" result is different from an unresolved reader evaluation.
    if answer["status"] != "unqualified" or answer["unknown"]:
        raise ValueError("Unexpected TI-03 reader status")
    ledger, = answer["trace"]
    return ledger["evidence"].keys()


class Review:
    """Keep the caller's display policy outside the immutable product."""

    def __init__(self, product):
        document = read_package(product)
        self._engine = Engine(document, sha256=DOCUMENT)
        if self._engine.identity["engine"] != "1.1.1":
            raise ValueError("Expected Commons Engine 1.1.1")
        self._claims = {key for key, item in document["evidence"].items()
                        if item["status"] == "supported"}
        operations = document["rules"]["operations"]
        self._rules = {name: set(operations[name]["evidence"])
                       for name in ("eligible", "complete", "assess")}

    def view(self, attempt_bytes, hold_bytes):
        """Read two UTF-8 JSON inputs. Retain the originals for local replay."""
        attempt, keys = parse(attempt_bytes), parse(hold_bytes)
        if (type(keys) is not list or any(type(k) is not str or k not in self._claims for k in keys)
                or len(set(keys)) != len(keys)):
            raise ValueError("Expected a list of distinct TI-03 claim keys with exact revisions")
        held = set(keys)
        # Validate even when no rule can run.
        if (type(attempt) is not dict or set(attempt) != {
                "method_id", "attempt_id", "proved", "failed", "cancelled"}
                or type(attempt["attempt_id"]) is not str or not attempt["attempt_id"].strip()
                or type(attempt["method_id"]) is not str or type(attempt["cancelled"]) is not bool
                or any(type(attempt[k]) is not list or any(type(t) is not str for t in attempt[k])
                       for k in ("proved", "failed"))):
            raise ValueError("Expected one attempt as described in examples/README.md")

        method = attempt["method_id"]
        inspection = self._engine.run("inspect", id=method)
        direct = held & _trace(inspection)
        row = inspection["value"]
        if row["id"] != method or row["facts"]["kind"]["value"] != "method":
            raise ValueError("Expected an exact method ID")

        decisions = {}
        for name, evidence in self._rules.items():
            shared = held & evidence
            decision = {"rule_holds": sorted(shared), "reader_status": None, "value": None}
            if not direct and not shared:
                args = dict(id=method, proved=attempt["proved"], failed=attempt["failed"])
                if name == "assess":
                    args["cancelled"] = attempt["cancelled"]
                answer = self._engine.run(name, **args)
                if held & _trace(answer):
                    raise ValueError("Unexpected held dependency")
                decision.update(reader_status=answer["status"], value=answer["value"])
            decisions[name] = decision
        return {
            "identity": self._engine.identity, "method_id": method,
            "attempt_sha256": digest(attempt_bytes), "holds": sorted(held),
            "method_holds": sorted(direct), "decisions": decisions,
            "notice": "Local review only. No withdrawal, approval or permission is implied.",
        }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("product", type=Path)
    parser.add_argument("attempt", type=Path)
    parser.add_argument("holds", type=Path)
    args = parser.parse_args()
    try:
        review = Review(args.product)
        result = review.view(args.attempt.read_bytes(), args.holds.read_bytes())
    except (OSError, ValueError):
        parser.error("Check the TI-03 product, attempt and exact hold list in examples/README.md")
    sys.stdout.buffer.write(encode(result))


if __name__ == "__main__":
    main()
