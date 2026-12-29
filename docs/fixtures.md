# Offline development exercises

Use Python 3.12. In an isolated environment check out the three revisions in
[governance](governance.md) and AGENTS.md as sibling folders named standard,
reader and policy. Install from local checkouts and a wheel cache for offline use.
With setuptools and wheel installed, run from this repository.

```sh
python -m pip install --no-index --find-links ../wheels -r ../policy/tools/sces/requirements.txt
python -m pip install --no-index --no-deps --no-build-isolation ../reader
python ../policy/tools/sces/validate.py --repo . --repository software-commons/task-index
python tools/check.py
python -m unittest discover -s tests -p test_tasks.py -v
python -m unittest discover -s tests -p test_bindings.py -v
python tools/build.py fixture.zip
python examples/client.py fixture.zip
python ../standard/tools/qualification/knowledge.py fixture.zip tests/fixtures/cases.json --fixture
```

Inspect knowledge.json, the schema and the entity attachments directly in the ZIP.
All profiles are invented. Neither an attachment hash nor a positive boolean is
evidence of an actual event. No approval is installed. Case labels are provisional
test designations, pending independent review. Raw inspect includes missingProof,
an intentionally null fact used for three-valued decisions, so inspection returns
an unresolved status. No ranking or workflow composition is supported.

For an invoice use select with result "invoice reconciled" and object "invoice".
Use find for ambiguous names such as review. Pass the selected id to alternatives
and compare the two method IDs. Both require support and agreement. Compare with
Approve invoice, which additionally requires its own decision and mandate in place
of agreement. Pass proved and failed as lists of criterion names scoped to that
submission. Unrelated tokens confer no proof. A failed agreement overrides a
simultaneous positive. Inspect blockers and remedies. For a corrected submission
evaluate a fresh set of facts. Use assess with cancelled set explicitly to classify
disposition and complete to check evidence alone. Never use either to approve payment.
The client repeats the comparison for testing versus building a revision. Tool names
and encodings are outside task identity. Traversal order has no procedural meaning.

## Mapping review and withdrawal rehearsal

Run `python tools/bindings.py fixture.zip mapping.json` to inventory projected labels,
aliases, fields, links and operations. Each path binds the canonical value digest
to evidence keys. The document digest includes metadata and attachment hashes.
Review the source bytes, applicability and rights of each assertion separately.
This inventory cannot establish entailment or authority.

For a future selection, first verify the active SCES report, all attachments,
the pinned interpreter and the shared selection check. Supply check_mapping
with the selected claim ID and revision pairs from that report and the reviewed
mapping digest from independent custody. Never trust a digest supplied by the kit.
The synthetic ledger deliberately fails this check.

For a correction use impact on the historical map with the exact locator and
revision. Repeat for every dependent claim in the SCES closure. Suspend affected
authorizations, notify downstream owners through the approved procedure, rerun
all returned operations and retain the prior map and decision for historical replay.
A new mapping requires fresh review even when its claim list is unchanged.
