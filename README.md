# Task Index

Task Index describes what a person needs to achieve and which facts establish
completion. The same outcome can have different methods. Starting a request,
matching an invoice and recording approval require different evidence.

## Version 1.0.0 release candidate

The [offline knowledge document](knowledge/knowledge.json) covers nine tasks,
17 methods and ten reusable subgoal identities across transaction processing,
information handling and software work. Inspect the [coverage register](registry/coverage/current.json),
[scope decisions](research/reconciliation.md), [operation contracts](research/operations.md)
and [release instructions](docs/release.md). These are scoped interpretations
of public procedures. No publication, trust receipt or external certification
is implied. [Synthetic examples](docs/fixtures.md) are separate.

With the pinned Commons Engine installed, run the read-only client and compare
the two invoice methods, then inspect the decision that requires authority.

```sh
python examples/client.py knowledge
python -m commons_engine knowledge compare --input '{"left":"Manual receipt selection","right":"Assisted receipt suggestion and confirmation"}'
python -m commons_engine knowledge complete --input '{"id":"approve invoice","proved":["invoice identified","option enabled","manually approved status"],"failed":[]}'
python ../standard/tools/qualification/knowledge.py knowledge/knowledge.json knowledge/cases.json --index . --report-sha256 bcbb0189de84cd60e00eae63ed542348eca0dc758efcf807191aa71329b6c699
```

The last completion query is unresolved because authority proof is missing.
For a reconciliation use receipt available, within applicable tolerance and
match executed as the three positive tokens. A discrepancy explicitly failing
the tolerance blocks success. After correction supply fresh proof of all
three. A missing receipt leaves completion unresolved. These are caller
assertions within one submission. The client never performs business actions.

## Record maintenance

Production identities follow schemas/domain/identity.json. Original factual
profiles live in selected SCES claims as JSON-encoded values grouped by six
predicates. Each binding names a claim ID and decimal revision separated by
@. Materialize names, facts and relations with `python -m tools.production`
after freezing the input commit and checking the selection. For a new reviewed
selection use `--write` to regenerate the projection and output mapping.
Allocate a random lowercase UUID in 32 hex digits. Use the first two digits as the
permanent shard and the full ID as the JSON filename. Add the complete profile,
including role, outcome, object, proof requirements and exception handling.
Use local IDs for requires and alternative links. Search and incoming links
can be derived from owning records. Rebuild and run the documented tests.
A rename retains its ID and old name as an alias. Retire without deletion.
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

Own the business meaning of an invoice or reservation. Format owns encoding. Workflow owns order. Observations supply measured burden. Keep specific customer records private. References to entities governed elsewhere should identify the owner and immutable release or revision; they do not transfer authority. Distinguish an external source citation from a cross-index data dependency.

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

Follow [governance](docs/governance.md), the [research plan](research/plan.md)
and the [frozen discovery boundaries](research/discovery.md). Registry candidates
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
