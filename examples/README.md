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
