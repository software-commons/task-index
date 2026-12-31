"""Replay synthetic TI-03 attempts on one listed stash entry per scenario."""
import sys

from commons_engine import Engine, encode

from .snapshot import DOCUMENT, snapshot


APPLY = "6417184b107a50de805259f09757bfb0"
POP = "fc2759b341ef5246b881f2f565108bc7"


def replay(product):
    """Keep initial conditions and observations at the agreed cutoff together."""
    reader = Engine.open(product, sha256=DOCUMENT)
    ready = ["stash available", "working tree matches index"]
    intended = ready + ["removal intended"]
    applied = ["changes applied", "conflicts absent or resolved"]
    removed = ["entry removed after successful application"]

    # These are independent histories. No evidence is carried between them.
    def case(name, proved, failed=(), *, method=POP, cancelled=False):
        return snapshot(reader, method, name, proved=proved, failed=list(failed),
                        cancelled=cancelled)

    return [
        case("apply-retained", ready + applied + ["stash retained"], method=APPLY),
        case("pop-automatic", intended + applied + removed),
        case("conflict-open", intended, ["conflicts absent or resolved"] + removed),
        case("removal-unknown", intended + applied),
        # A later manual removal falls outside this closed attempt.
        case("still-listed-at-cutoff", intended + applied, removed),
        case("manual-before-cutoff", intended + applied + removed),
        case("removal-disputed", intended + applied + removed, removed, cancelled=True),
        case("intent-unknown", ready + applied + removed),
        case("cancelled", intended + applied + removed, cancelled=True),
    ]


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python -m examples.stash_replay PRODUCT")
    try:
        result = replay(sys.argv[1])
    except (OSError, ValueError):
        raise SystemExit("Expected the TI-03 product and Commons Engine 1.1.1") from None
    sys.stdout.buffer.write(encode(result))
