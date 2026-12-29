"""Bootstrap controls. Replace the publication lock only with reviewed production gates."""
import json
from pathlib import Path

from commons_engine import VERSION

policy = "ab26f278422772f2d9e5d4dd016407d14372a710"
standard = "2db0a594e7dbc50c62659c9e306e9c2e3c48a0da"
bundle = "14da3f31f697ab828d4a4560f060dbe511861020db54bea7bc531e20ea0855ce"
adoption = json.loads(Path("sces/adoption.json").read_bytes())
agents = Path("AGENTS.md").read_text(encoding="utf8")
caller = Path(".github/workflows/sces-ci.yml").read_text(encoding="utf8")
if VERSION != "1.1.1" or any(pin not in agents for pin in (policy, standard, bundle)):
    raise SystemExit("Incompatible governance or engine revision")
if adoption["policy_sha256"] != bundle or caller.count(policy) != 2:
    raise SystemExit("Evidence pin mismatch")
if set(adoption["predicates"]) != set("intent responsibility information success exception method".split()):
    raise SystemExit("Incomplete domain coverage")
if any(not v["targeted_review"] for k, v in adoption["predicates"].items() if k != "intent"):
    raise SystemExit("Targeted review required")
if any(Path(p).exists() for p in ("sces/publication.json", "sces/releases", "knowledge", "registry/entities")):
    raise SystemExit("Production requires reviewed claim mapping and interpretation gates")
print("Development only. No publication.")
