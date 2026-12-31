# Keeping a Task Index attempt

Use [snapshot.py](snapshot.py) when your application reuses evidence lists. The original [TI-03 client](client.py) retains references to its caller's lists. Clearing or repopulating them can change the saved observations without recomputing the decision. The snapshot example copies both lists before calling the original client. Treat the returned object as mutable. Save its encoded bytes before editing it.

From the full checkout with Commons Engine 1.1.1 installed, save the following as `attempt.json`.

```json
{
  "method_id": "4beb85ec5e564c0ead976bea5a72c83c",
  "attempt_id": "scan-1",
  "proved": ["source available", "scanner available"],
  "failed": [],
  "cancelled": false
}
```

```sh
python -B -m examples.snapshot knowledge attempt.json
```

Use the same attempt, scope, role and unit for every observation. Supply only known tokens. This scanner example is eligible. Its completion is unknown, so `eligibleCompleted` is false. Check the individual statuses, unmet requirements and cancellation state before using a result. A method can have different subgoals from its objective. Their order implies no execution sequence.

The example accepts only the pinned TI-03 document, including the same document in `product.zip`. It runs from this source checkout. Keep the historical offline kit intact and follow the [release guidance](../docs/release.md). Caller observations confer no authority.

## Which answers can I show during a review?

Suppose a reviewer asks you to pause use of one claim. Keep the same
`attempt.json` and save this hypothetical list as `holds.json`.

```json
["path-grant-success@1"]
```

```sh
python -B -m examples.review_hold knowledge attempt.json holds.json
```

The scanner method does not cite that claim. The shared completion and
assessment rules do. The [rule compiler](../tools/rules.py) uses success
claims across methods and responsibility claims across eligibility checks.
Try these lists in turn with the same scanner attempt.

| Caller holds | Eligibility | Completion | Assessment |
| --- | --- | --- | --- |
| `[]` | eligible | unknown | unknown |
| `["path-grant-success@1"]` | eligible | held | held |
| `["path-grant-responsibility@1"]` | held | unknown | unknown |
| `["path-enter-information@1"]` | held | held | held |

[The example](review_hold.py) skips all three decisions on a direct
method hit (`method_holds`). Each decision also lists its own
`rule_holds`. A skipped decision has JSON `null` for both `reader_status`
and `value`. A returned `"unknown"` means the reader ran and the attempt
lacks proof. Neither case establishes failure. Read the three values
separately. The view omits the combined Boolean, method details and
observations. Every returned value remains `unqualified`.

Use only distinct, exact claim keys from `evidence` in the pinned
[TI-03 document](../knowledge/knowledge.json), including the revision
after `@`. Supply all affected claims yourself, including dependencies.
An empty list means you supplied no holds. This example cannot establish
that the list is current or complete. It changes no evidence and makes
no finding about a source or its withdrawal. For a real correction follow
the [withdrawal procedure](../docs/release.md#correction-and-withdrawal).

Use UTF-8 JSON. Keep both inputs locally for replay. The result includes
the SHA-256 of the exact attempt file, sorted holds and the document
identity. A digest does not make sensitive observations anonymous.
Use synthetic observations here. No approval or permission is granted.

## Does resolving a conflict prove that the stash entry was removed?

Run nine independent examples from this checkout with Commons Engine 1.1.1.

```sh
python -B -m examples.stash_replay knowledge
```

The [replay](stash_replay.py) reads the pinned TI-03 document. You can also
pass `product.zip`. It never runs Git or modifies a repository. The JSON
array contains one [snapshot](snapshot.py) per synthetic attempt.

Each attempt covers one user recovering one listed entry. Record eligibility
conditions at the start and outcomes at a checkpoint chosen in advance.
Keep that same entry and attempt throughout. In these examples the caller
allows manual recovery before the checkpoint. A later action falls outside
the closed attempt.

| Attempt | eligible | complete | assess | eligibleCompleted |
|---|---|---|---|---|
| apply-retained | eligible | complete | complete | true |
| pop-automatic | eligible | complete | complete | true |
| conflict-open | eligible | failed | failed | false |
| removal-unknown | eligible | unknown | partial | false |
| still-listed-at-cutoff | eligible | failed | failed | false |
| manual-before-cutoff | eligible | complete | complete | true |
| removal-disputed | eligible | conflicting | conflicting | false |
| intent-unknown | unknown | complete | complete | false |
| cancelled | eligible | complete | cancelled | false |

Compare the fourth and fifth snapshots. Both supply evidence of application
and conflict resolution. Checking the list alone leaves removal unproved.
In the fifth, the caller explicitly observed the same entry still listed
at the checkpoint. Removing it later cannot revise that observation.
Look for the removal token under `outcome_requirements.missing` or
`outcome_requirements.failed`. In the seventh case contrary observations
at the same checkpoint take precedence over cancellation.

Compare `pop-automatic` with `manual-before-cutoff`. In the latter
scenario the original Git command failed with a conflict. The caller
then observed successful manual recovery and removal before the
checkpoint. TI-03 reports the recovery outcome as complete in both
cases. That result cannot tell you whether the command succeeded or
who removed the entry. A component label supplies no observation.
Apply has a separate requirement to retain the entry.

Both methods cite the same six revisions in `evidence`. The snapshots
are unqualified and grant no permission. To simulate holding one revision,
use the [review example](#which-answers-can-i-show-during-a-review) with
the corresponding method and observations.

## Did the goods reach stock?

Run the [two-step receiving attempt](receiving.json) from the checkout.

```sh
python -B -m examples.snapshot knowledge examples/receiving.json
```

This fictional attempt has a confirmed purchase order, the right
receiving setup and evidence of arrival at the intended input location.
The receipt is done. Nothing yet establishes the linked transfer or the
stock update. Look under `outcome_requirements.missing` for those gaps.

The [routing condition](../sces/records/claim/path-receive-responsibility--1.json)
is about the destination. The [review limitations](../sces/records/verification/review-path-receive-responsibility--1.json)
allow automatic routing. A verified default can establish
`correct input location selected` for this specific order. A warehouse
setting alone cannot tell you where this order went. If you lack evidence,
omit the token. Put it in `failed` only with evidence to the contrary.

Save separate copies for these independent scenarios. For the second row,
add both `internal transfer validated` and `stock updated` to `proved`.
For the final three rows, start with that second row and vary only the
destination evidence.

| Scenario | eligible | complete | assess | eligibleCompleted |
| --- | --- | --- | --- | --- |
| As supplied, receipt into input only | eligible | unknown | partial | false |
| Transfer and stock update confirmed | eligible | complete | complete | true |
| Destination omitted | unknown | complete | complete | false |
| Destination token moved to failed | ineligible | complete | complete | false |
| Destination token in both lists | conflicting | complete | complete | false |

Some rows deliberately mix adverse routing evidence with a reported
[successful transfer](../sces/records/claim/path-receive-success--1.json).
Completion evaluates those reported outcomes independently of eligibility.
For the separate direct route, use its own method and observations.
Never borrow an observation from another order, route or attempt. These
unqualified results confer no permission and verify no physical movement.
