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
    "history/ti-v1/knowledge/knowledge.json": "19606f9db79ef581ee0d630502c7f54a6768efba8956a128187b6be997d4c7c6",
    "history/ti-v1/knowledge/mapping.json": "e695edc51627198ba3542facdb6d9a477cae7cc0059175c23d6b6d0101ebd081",
    "history/ti-v1/knowledge/cases.json": "9516683d6bbc360d488ec2275f728ac994a8b2d91b12f1b8df48b60aed66d1e8",
    "sces/releases/ti-v1/claims.json": "188214cf1161630b0ab22eb214766729e0a3027297d1451ab512ebd0320aaecc",
}
pins.update({
    "history/ti-02/sces/publication.json": "3d871f30164c0d6666312b1231835f0c0e34a63780188c873312375291b5f189",
    "history/ti-02/knowledge/knowledge.json": "b9e65b90efa956be0a36b808b4ab4226876d5283e466e00fd92003b0bb763916",
    "history/ti-02/knowledge/mapping.json": "15b5cda1da3c202fb8e5061dfca34c20b9bd21a3f3772646c629e9f927c8a89c",
    "history/ti-02/knowledge/cases.json": "15eda206a93678f5370316409da54a468b770691e3879f103f12703690464fb8",
    "NOTICE": "d3e2906a1ce60e16d61836367330dd1b0cf7a3f7ec9729a13e04ee276c9a51f6",
    "LICENSE": "cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30",
    "LICENSE-DATA": "9e5f1b3c610b9c2da5c313bf81d577a7d1acec686bdb0384edefa6df0f90cd94",
    "registry/coverage/snapshots/ti-02.json": "77471f771e7e2b5dca0ba173f653fe84ec71634199508ed1f6ec27bce558ef09",
    "sces/releases/ti-02/qualification.json": "9bb3733527d864a420a370fbc1278b636e3a80f9aa9967cad033fc666d2adbde",
    "sces/releases/ti-02/claims.json": "9b90b15f59d0eb4f574c482576226450598a251b272112cbfaf475ab04fcbcbd"
})
pins.update({
    "sces/publication.json": "5055d424cb7ccd37511c1b21c5220ee4cb1ca57ffa16afe555a901814adfded5",
    "knowledge/knowledge.json": "37ba0116aaee665b7edef568686271b5404338b0d6cb65af06b1ce2208909723",
    "knowledge/mapping.json": "af3dcccb73dd553d15a38bb431e9bbb774096e41e52a6482b28758e5471e1bda",
    "knowledge/cases.json": "f7db843bdf27ba10bdaf0b7542efeb06964ee6365c742cd84e5b1d4c73f1632c",
    "registry/coverage/current.json": "2c46065b31c9c657c240379edafbf957ffb53f82e175e4c58dfbc2d8df1617e0",
    "research/ti03/expected.json": "d57eaeef3056af825e4e7f052f805623834b2465e5269d8f03f95f5a74081239",
    "research/ti03/expected.md": "05b311bc53cb874eb90f37a1f0930957556dc96cffdbd788af51e62390571cd8",
    "research/ti03/decisions.psv": "0ea4eda1ac1b42b60dd84d6a997d4140393ae3d498be732f31a9a8241487b005",
    "tests/test_expansion.py": "cf8bad01e4af513ef9e88bfbeecf4a3edfba16045e4523fd9aabd03deaf7fd97",
    "sces/releases/ti-03/qualification.json": "ba30730be16965b381734a33eae4af1201c3786b521fe303bd9d702f6c462347",
    "sces/releases/ti-03/claims.json": "f7c9a91415c4fc96db339043cf50deeeabdad07966b21e613b9d3b1f9b9cc493"
})
for path, expected in pins.items():
    if sha256(Path(path).read_bytes()).hexdigest() != expected:
        raise SystemExit(f"Candidate digest mismatch at {path}")
knowledge = Path(".github/workflows/knowledge-ci.yml").read_text(encoding="utf8")
if knowledge.count(standard) != 2 or pins["sces/releases/ti-03/qualification.json"] not in knowledge:
    raise SystemExit("Interpretation caller drift")
if Path("sces/advisories/ti-v1.json").exists():
    raise SystemExit("TI-01 withdrawn")
if Path("sces/advisories/ti-02.json").exists():
    raise SystemExit("TI-02 withdrawn")
if Path("sces/advisories/ti-03.json").exists():
    raise SystemExit("TI-03 withdrawn")
print("Candidate bytes verified. No publication authority.")
