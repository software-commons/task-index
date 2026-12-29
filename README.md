# Task Index

Task Index describes what a person needs to achieve and which facts establish
completion. The same outcome can have different methods. Starting a request,
matching an invoice and recording approval require different evidence.

## Unpublished 1.0.2 candidate

The [offline knowledge document](knowledge/knowledge.json) covers **29 task
objectives, 59 methods and 41 subgoals**. Another 332 activity records
support discovery. A matching activity title supplies no completion rule.
Read [the coverage study](research/ti02/results.md), [operation contracts](research/ti02/operations.md)
and [reproduction instructions](docs/release.md). No approval receipt is included.

### Can this route be used, and did it work?

A scanner can be available before any value has been entered. A recipient
can receive an error report while the incorrect value remains in place. For
each question, use the evidence appropriate to that route and one attempt.

With Commons Engine 1.1.1 installed, try the following from the repository root.

```sh
python examples/client.py knowledge
python -m commons_engine knowledge discover --input '{"query":"inventory"}'
python -m commons_engine knowledge compare --input '{"left":"Keyboard entry","right":"Scanner entry"}'
python -m commons_engine knowledge eligible --input '{"id":"Scanner entry","proved":["source available","scanner available"],"failed":[]}'
python -m commons_engine knowledge complete --input '{"id":"Correct the entry","proved":["error identified","error reported to supervisor"],"failed":[]}'
python ../standard/tools/qualification/knowledge.py knowledge/knowledge.json knowledge/cases.json --index . --report-sha256 ba30730be16965b381734a33eae4af1201c3786b521fe303bd9d702f6c462347
```

The scanner route returns eligible. The correction remains unknown.
Use `inspect` to read the evidence tokens and see which fields are unasserted.
Use the returned ID, dataset, edition and document SHA-256 together in joins.
A reader status of unqualified means no active approval was supplied.
The operation result is in value. A failed condition must be explicit.
Eligibility cannot prove completion or grant access.

### One attempt, three answers

Run the offline client above to see five variations on the same manual
approval method. The recorded status and action establish observed
completion in all five. They do not establish permission.

| Privilege evidence | Eligibility | Assessment | eligibleCompleted |
|---|---|---|---|
| Missing | unknown | complete | false |
| Denied | ineligible | complete | false |
| Both asserted and denied | conflicting | complete | false |
| Supplied | eligible | complete | true |
| Supplied, attempt cancelled | eligible | cancelled | false |

The example uses the stable method ID, a caller attempt ID and a single
snapshot. Review the two requirement reports, including any conflicting
tokens and untried alternatives. A true result describes the supplied facts.
It grants no approval. The reader still reports its own qualification status.

### Migration from 1.0.1

All 430 previous identities and their aliases remain stable. Schema and rules
2.1.0 add decomposition and bounded rule compilation. Inspect each method's
local parts and its parent's shared parts separately. An empty list carries
no completeness guarantee. See the [20 decisions](research/ti03/results.md).
The original edition and client are retained in [history](history/ti-02).
Replay that full checkout at 8edb6de6d9c8bc3f2a021f5497431ecbac64eca9.

### Migration from TI-01 to TI-02

All 36 original IDs survive. The profile schema and rules both advance to
2.0.0. `complete` now returns a categorical string. Compare it explicitly
with `complete`. Never coerce it to Boolean. Method completion requires the
shared result and route evidence. `eligible` evaluates the stated conditions
for that method. Resolve the role and authority in context. For discovery,
use `find` on names and `discover` for inventory descriptions. Use `select`
for exact task outcome and object pairs. Alternatives and parts are IDs.

Broad aliases such as review, verify value, submit invoice and run tests
could imply the wrong result. Use Check entered data for comparison, Initiate
invoice approval for routing and Verify a test set for demonstrated passage.
Use the method Correct the entry or Report to supervisor for a specific
disposition. The alias correct value resolves to the correction method.
[Historical files](history/ti-v1) preserve the prior lookup table and cases.
The [baseline investigation](research/ti02/baseline.json) and original
[study](research/discovery.md) remain available. Replay the earlier kit from
04897e085869c53657c014a8156c9fa1264fcf34. See [all alias changes](docs/migration.md). Publication is reserved.

## Record maintenance

Production identities follow schemas/domain/identity.json. Original factual
profiles live in selected SCES claims as JSON-encoded values grouped by six
predicates. Each binding names a claim ID and decimal revision separated by
@. Materialize names, facts and relations with `python -m tools.production`
after freezing the input commit and checking the selection. For a new reviewed
selection use `--write` to regenerate the projection and output mapping.
Allocate a unique lowercase UUID in 32 hex digits. Use the first two digits as the
permanent shard and the full ID as the JSON filename. Add the complete profile,
including role, outcome, object, proof requirements and exception handling.
Use local IDs for requires and alternative links. Search and incoming links
can be derived from owning records. Rebuild and run the documented tests.
A rename retains its ID. Keep only accurate aliases. Retire without deletion.
Use replacedBy, splitInto or mergedInto links for successors. Preserve old editions.

Canonical admission additionally requires independent approval and exact selected
claim revisions for every assertion. Reserve registry/candidates for leads and
dispositions, registry/entities for qualified identities, registry/coverage/current.json
and registry/coverage/snapshots for dated assessments. Keep immutable evidence in
sces/records and permitted source bytes in sces/artifacts. Reserve sces/publication.json
and sces/releases for frozen selections and reports. No upstream data or executable
plugin is required. Original software uses [Apache-2.0](LICENSE). Original data, rules, schemas and documentation use [CC BY 4.0](LICENSE-DATA). See [NOTICE](NOTICE) for attribution and third-party exclusions.

## Purpose

Identify the human outcome that must be achieved, independently of the current tool. This domain merits independent stewardship because its identities, evidence, revisions, and maintenance cadence differ from those of its neighbors. A completed index should let a reader identify the relevant subject, distinguish its variants and conditions, trace its evidence, and understand where the answer is unknown. Software Commons can reuse that reference across domains; engineers can use it to make decisions without conflating different meanings or contexts.

## Information coverage

The intended inventory includes: Objectives, tasks, subgoals, triggers, input and output information objects, success conditions, exceptions, practical problems, harms and alternative ways of achieving the outcome. Records should preserve stable identities and aliases, applicable classifications and relationships, source editions, version or time boundaries, historical changes, and conditions that affect interpretation. Where quantities or results are relevant, record their units, method, context and uncertainty rather than treating a bare value as universal. Expected evidence includes published procedures, occupational task inventories, documented practices and approved de-identified field studies.

## Examples

These are illustrative modeling examples, not qualified research findings:

- Invoice reconciliation has the same intended outcome whether performed manually or with software.
- A task to approve an invoice is distinct from matching it when its completion criteria and responsible actor differ.

## Scope and ownership boundaries

Describe the objective and scoped business object of an invoice or reservation. Format owns encoding. Workflow owns order. Observations supply measured burden. Keep specific customer records private. References to entities governed elsewhere should identify the owner and immutable release or revision; they do not transfer authority. Distinguish an external source citation from a cross-index data dependency.

## Dependencies

Required inputs apply to the named cross-index output at the proposed scope, not to all independent research. Conditional inputs become necessary for the specific assertion or question that activates them. An external source can be consulted without requiring a Commons release.

### Required upstream data

None.

### Conditional upstream data

None.

### Independent external evidence

Published procedures, occupational task inventories, documented practices and approved de-identified field studies.

### Direct downstream consumers

- [workflow-index](https://github.com/software-commons/workflow-index) — steps, outcomes and business objects.
- [workload-index](https://github.com/software-commons/workload-index) — unit of work.
- [observation-index](https://github.com/software-commons/observation-index) — task effort or incidence.
- [software-atlas](https://github.com/software-commons/software-atlas) — objective and task.

## Evidence and methodology

Follow [governance](docs/governance.md), the [research plan](research/ti02/brief.md)
and the [frozen discovery boundaries](research/ti02/design.md). Registry candidates
remain separate from approved identities. Check dispositions and evidence
validity before using an exact revision. Consult the [index policy](https://github.com/software-commons/.github/blob/2db0a594e7dbc50c62659c9e306e9c2e3c48a0da/docs/INDEX_POLICY.md)
and the pins in AGENTS.md.

## Relationship to Software Atlas

[Software Atlas](https://github.com/software-commons/software-atlas) is intended to use independently versioned knowledge to compare existing alternatives and evaluate opportunities for improvement. For example, invoice reconciliation has the same intended outcome whether performed manually or with software. Atlas would combine the applicable evidence with a user's requirements and scenario, retaining uncertainty rather than treating this example as a finding.

## Related repositories

- [workflow-index](https://github.com/software-commons/workflow-index) — Represent how work gets done and which combinations of abilities can achieve it.
- [workload-index](https://github.com/software-commons/workload-index) — Specify how much work, of what mix, must be handled under which conditions.
- [observation-index](https://github.com/software-commons/observation-index) — Preserve comparable observations about demand, supply and actual outcomes over time.
- [software-atlas](https://github.com/software-commons/software-atlas) — Help managers choose an intervention and developers judge the incremental value of a proposed project.
- [Software Commons governance](https://github.com/software-commons/.github) — shared mission, policies and standards.
