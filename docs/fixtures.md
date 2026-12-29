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
python -m unittest discover -s tests -v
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
