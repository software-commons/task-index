# Task Index licensing and attribution

This source revision follows the [Software Commons convention](https://github.com/software-commons/.github/blob/8170ae0ee06e5fedbe2ade9e562c66a4ab85beb9/docs/LICENSING.md)
for original work that contributors own and are authorized to license.

[Apache-2.0](LICENSE) covers original software, including tools,
executable examples and tests. Original data, rules, schemas and
documentation use [CC BY 4.0](LICENSE-DATA).

Retain the **Software Commons Task Index** credit requested in
[NOTICE](NOTICE), including its O*NET source credits, modification notes
and trademark statement. Follow each source record's reuse limits.
Original source pages are excluded. Shared policy templates and
dependencies retain their own terms. No payment authority is conferred.

## Credit and scope

Credit [**Software Commons Task Index contributors**](https://github.com/software-commons/task-index).
For [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) material,
give the title, edition or revision, source and license links, and describe
changes. Retain individual credits, copyright and modification notices.

Apply the terms to each part of mixed material. Earlier grants, specific
notices and the terms supplied with earlier releases remain in effect.
This notice grants no rights in third-party works, source captures,
private evidence or marks. Exclude material with unresolved permission
from distribution. No endorsement or release approval is implied.

## Offline review copies

The reviewed TI-03 kit predates this guide. From the repository root,
use the pinned environment and checks in docs/release.md to produce
`offline.zip`. Pair that file with this guide for internal review.

```sh
python -I -B examples/with_credits.py offline.zip task-review.zip
```

The output must be a new file. Extract it to find the guide, both
license texts, the original notice, checksums and the unchanged kit.
Keep them together. The kit's own product and historical reviews stay
at their original revisions. No review decision or publication approval
transfers to the outer ZIP. Recheck rights, evidence currency and release
authorization before distribution.
