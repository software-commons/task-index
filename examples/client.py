"""Read a local training kit without importing the builder or any index code."""
import json
import sys

from commons_engine import Engine


def scenario(engine, result, business_object, other):
    selection = engine.run("select", result=result, object=business_object)
    key, = selection["value"]["matched"]
    profile = engine.run("inspect", id=key)["value"]
    methods = engine.run("alternatives", id=key)["value"]
    comparison = engine.run("compare", left=key, right=other)
    return {
        "status": selection["status"],
        "task": profile["label"],
        "workflow": [item["label"] for item in methods if item["resolved"]],
        "workload_and_observation": profile["facts"]["unit"]["value"],
        "atlas": comparison["value"]["criteria"],
        "source": selection["identity"]["sha256"],
    }


if __name__ == "__main__":
    index = Engine.open(sys.argv[1])
    if (index.describe()["dataset"], index.describe()["edition"]) != ("task-index-synthetic", "0.1.0"):
        raise SystemExit("Unexpected training edition")
    for case in [("invoice reconciled", "invoice", "Approve invoice"),
                 ("checks passed", "revision", "Build revision")]:
        print(json.dumps(scenario(index, *case), indent=2))
