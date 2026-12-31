"""Keep a TI-03 attempt when the caller will reuse its evidence lists.

Run from the repository root with Commons Engine 1.1.1 installed.
    python -m examples.snapshot knowledge attempt.json
The first argument can also be the reviewed product.zip. Example attempt.json
    {"method_id":"4beb85ec5e564c0ead976bea5a72c83c","attempt_id":"scan-1",
     "proved":["source available","scanner available"],"failed":[],"cancelled":false}

Use exact method IDs and one current attempt, scope, role and unit. Omit
unknown tokens. The example is eligible and its completion remains unknown.
Read the method and objective parts separately. Neither their order nor
an empty list establishes a workflow or exhaustive decomposition. Parts
supply no proof. No receipt is installed and no permission is granted.
"""
import argparse
from pathlib import Path
import sys

from commons_engine import Engine, encode, parse

from .client import attempt


DOCUMENT = "37ba0116aaee665b7edef568686271b5404338b0d6cb65af06b1ce2208909723"


def _structure(engine, record):
    facts = record["facts"]
    parts = engine.run("components", id=record["id"])
    children = []
    for key in parts["value"]:
        item = engine.run("inspect", id=key)
        children.append({"id": key, "label": item["value"]["label"],
                         "evidence": item["value"]["evidence"], "status": item["status"]})
    return {
        "id": record["id"], "label": record["label"], "evidence": record["evidence"],
        "decomposition": (None if "decomposition" in facts["unasserted"]["value"]
                          else facts["decomposition"]["value"]),
        "components": children, "components_status": parts["status"],
    }


def snapshot(engine, method_id, attempt_id, *, proved, failed, cancelled):
    """Detach caller lists before running the original TI-03 decisions."""
    identity = engine.identity
    if identity["sha256"] != DOCUMENT or identity["engine"] != "1.1.1":
        raise ValueError("Expected the TI-03 document and Commons Engine 1.1.1")
    if type(proved) is not list or type(failed) is not list:
        raise ValueError("Expected proved and failed lists")
    event = attempt(engine, method_id, attempt_id, proved=proved.copy(),
                    failed=failed.copy(), cancelled=cancelled)
    method = engine.run("inspect", id=method_id)["value"]
    parent_id, = method["facts"]["parents"]["value"]
    parent = engine.run("inspect", id=parent_id)
    event["objective"] = _structure(engine, parent["value"])
    event["objective"]["status"] = parent["status"]
    event["method"] = _structure(engine, method)
    return event


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("product", type=Path)
    parser.add_argument("request", type=Path)
    args = parser.parse_args()
    try:
        request = parse(args.request.read_bytes())
        if type(request) is not dict or set(request) != {
                "method_id", "attempt_id", "proved", "failed", "cancelled"}:
            raise ValueError("Supply method_id, attempt_id, proved, failed and cancelled")
        engine = Engine.open(args.product, sha256=DOCUMENT)
        result = snapshot(engine, **request)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    sys.stdout.buffer.write(encode(result))


if __name__ == "__main__":
    main()
