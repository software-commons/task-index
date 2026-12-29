"""Check the independently reviewed candidate pins alongside both shared validators."""
import json
from hashlib import sha256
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


pins = {
    "sces/releases/ti-v1/qualification.json": "bcbb0189de84cd60e00eae63ed542348eca0dc758efcf807191aa71329b6c699",
    "knowledge/knowledge.json": "19606f9db79ef581ee0d630502c7f54a6768efba8956a128187b6be997d4c7c6",
    "knowledge/mapping.json": "e695edc51627198ba3542facdb6d9a477cae7cc0059175c23d6b6d0101ebd081",
    "knowledge/cases.json": "9516683d6bbc360d488ec2275f728ac994a8b2d91b12f1b8df48b60aed66d1e8",
    "sces/releases/ti-v1/claims.json": "188214cf1161630b0ab22eb214766729e0a3027297d1451ab512ebd0320aaecc",
}
for path, expected in pins.items():
    if sha256(Path(path).read_bytes()).hexdigest() != expected:
        raise SystemExit(f"Candidate digest mismatch at {path}")
knowledge = Path(".github/workflows/knowledge-ci.yml").read_text(encoding="utf8")
if knowledge.count(standard) != 2 or pins["sces/releases/ti-v1/qualification.json"] not in knowledge:
    raise SystemExit("Interpretation caller drift")
if Path("sces/advisories/ti-v1.json").exists():
    raise SystemExit("TI-01 withdrawn")
print("Candidate bytes verified. No publication authority.")
