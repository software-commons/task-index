# Task Index 1.0.0 candidate

This first edition represents nine documented task outcomes, 17 methods and ten
subgoals. The scope and cutoff are in research/discovery.md. It has no upstream
data dependencies. The reporting unit is one scoped task instance. It neither
grants approval nor predicts frequency or comparative cost. No published
release or installed trust decision is implied.

## Read offline

The product is knowledge/knowledge.json. Use UTF-8 JSON to inspect its records,
typed facts, links and operations or open the product with Commons Engine 1.1.1
at a86b40ced8a6c064b47033a14bcfcbd16f16a35f. Supply the knowledge directory
to examples/client.py. The example uses no publisher library. The consumer
compares receipt matching to manual approval and testing to building.

A method carries its parent profile for comparison. Only the task ID can
receive a positive completion decision. Use inspect for exceptions, compare
for shared and distinct fields and components for a prerequisite set. Do not
interpret returned ID order as a sequence. The review alias is ambiguous.
Select the object and intended result, then resolve a unique ID.
See research/operations.md for the exact input policy and residual uncertainty.

## Reproduce

Use a clean checkout with full history. Place the SCES checkout described in
AGENTS.md at ../policy, the pinned organization standard at ../standard and
the exact engine checkout at ../reader. Use Python 3.12, a private environment
and a local wheel cache containing pinned requirements, setuptools 80.9.0 and
wheel 0.45.1. The executable reader is installed separately.

```sh
python -m pip install --no-index --find-links ../wheels -r ../policy/tools/sces/requirements.txt setuptools==80.9.0 wheel==0.45.1
python -m pip install --no-index --no-deps --no-build-isolation ../reader
python ../policy/tools/sces/validate.py --repo . --repository software-commons/task-index --base 231b0139c35bc751bac2b2c0d7b71493d2c99800
python tools/check.py
python -m tools.production product.zip
python -m unittest discover -s tests -v
python examples/client.py product.zip
python -m tools.kit offline.zip
```

Run the pinned knowledge command in the repository README with the independent
report digest. Verify the artifact SHA-256 values against the reviewed revision.
Use the package only as a candidate until an owner decision in separate custody
binds the entire release. Adjacent checksums alone do not confer trust.

## Correction and withdrawal

Trace the affected source through the SCES dependency closure and exact
revisions. Use tools.bindings.impact to identify all directly mapped slots and
retest every affected operation and client. Suspend the external trust entry
immediately. Preserve the existing records and append corrected revisions.
To withdraw an active selection, add the corresponding SCES advisory including
the prior report digest, date, reason and affected claims while removing the
selection. Coordinate the reviewed gate change to the inactive state and
withdraw the affected consumer surfaces. Notify downstream owners and publish
the correction through the authorized path. A successor selection must bind
the prior qualification report and undergo fresh reviews and complete checks.

For replay supply the original inputs, checked bytes, reader and original
independently pinned receipt with replay_at within its validity window.
Historical output cannot restore current approval. The earliest scheduled
recheck is 2027-03-28T00:00:00Z. Reopen immediately on an earlier trigger.
