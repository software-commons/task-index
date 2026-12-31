# Replaying the occupational assignment check

Use this check to examine the cross-edition assignment result recorded under
`challenge.results` in the [frame reviews](../sces/records/verification/review-frame-4-a-1-a-1--1.json).
Two tasks within one occupation can exchange their detailed activities while
every profile and group count stays the same.

Use a full Task Index Git checkout with the TI-03 source commit
`51ded83f525de1e83fc8d4b61541fa9d27d2ca25` available. Run from the repository
root with Python 3.12 and Git. The first command needs only synthetic ZIPs
created during the test. For the second command supply local copies of the
[31.1](../sces/records/source/onet31--1.json) and
[31.0](../sces/records/source/onet30--1.json) CSV archives in that order.
Keep them outside the repository. Follow [NOTICE](../NOTICE) and the
[source reuse guidance](../ATTRIBUTION.md).

```sh
python -ISB tests/test_assignments.py -v
python -ISB tests/replay_assignments.py ../db_31_1_csv.zip ../db_31_0_csv.zip
```

The replay checks both archive digests before parsing. In a private module it
runs the digest-pinned historical [reader](../tools/population.py). It observes
one set-valued join per edition and compares each with the occupation code,
task ID and detailed activity ID read separately by CSV column name. It then
compares the assignment sets across editions, the census summary apart from
the ordered group curve, and the intermediate profiles against the archived
inventory claims. It prints counts only. An unexpected reader, lost join,
different assignment or changed projection stops the replay. Investigate
the source edition, review assertion and affected profiles before relying on
the comparison. A new edition requires separate review.

The check relies on the exact reader structure and a shared CSV library.
It does not independently reconstruct the hierarchy, verify publisher
authenticity or establish procedure coverage. The editions share one
publisher. This additional diagnostic changes no claim, review or release
decision.

The [O*NET® 31.1 and 31.0 Databases](https://www.onetcenter.org/db_releases.html)
are from the U.S. Department of Labor, Employment and Training Administration
(USDOL/ETA), under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
The check groups and compares assignments and historical profiles. O*NET
is a trademark of USDOL/ETA. USDOL/ETA has not approved, endorsed or tested
these changes.
