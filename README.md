# Task Index

Task Index is intended to identify the human outcome that must be achieved, independently of the current tool. It will make this knowledge independently usable by software researchers and practitioners, with the distinctions needed to interpret and compare it.

## Development status

This development branch provides [synthetic offline exercises](docs/fixtures.md).
Protected adoption, [research](research/plan.md), independent qualification,
licensing and publication remain pending. See [governance](docs/governance.md).

## Record maintenance

Development inputs live in tests/fixtures/entities and follow schemas/domain/entity.json.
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
plugin is required. No repository or upstream data license is assumed.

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

Future work should identify authoritative primary sources for each kind of claim, inspect exact editions and relevant passages, and record provenance, scope, conditions and reuse restrictions. Claims need stable identities and revisions, explicit evidence and independent verification; preserve conflicting evidence and distinguish unknown, untested and inapplicable from negative results. Explain discovery methods, coverage, exclusions and remaining gaps without implying completeness. Publish reproducible versioned outputs with immutable references and qualification evidence only when applicable gates have been satisfied.

The [index policy](https://github.com/software-commons/.github/blob/main/docs/INDEX_POLICY.md), [index repository standard](https://github.com/software-commons/.github/blob/main/docs/standards/INDEX_REPOSITORY_STANDARD.md), and [evidence standard](https://github.com/software-commons/.github/blob/main/docs/standards/EVIDENCE_STANDARD.md) govern future work. SCES adoption is required before substantive research. This charter does not claim those controls have already been implemented or passed.

## Relationship to Software Atlas

[Software Atlas](https://github.com/software-commons/software-atlas) is intended to use independently versioned knowledge to compare existing alternatives and evaluate opportunities for improvement. For example, invoice reconciliation has the same intended outcome whether performed manually or with software. Atlas would combine the applicable evidence with a user's requirements and scenario, retaining uncertainty rather than treating this example as a finding.

## Related repositories

- [workflow-index](https://github.com/software-commons/workflow-index) — Represent how work gets done and which combinations of abilities can achieve it.
- [workload-index](https://github.com/software-commons/workload-index) — Specify how much work, of what mix, must be handled under which conditions.
- [observation-index](https://github.com/software-commons/observation-index) — Preserve comparable observations about demand, supply and actual outcomes over time.
- [software-atlas](https://github.com/software-commons/software-atlas) — Help managers choose an intervention and developers judge the incremental value of a proposed project.
- [Software Commons governance](https://github.com/software-commons/.github) — shared mission, policies and standards.
