# [Request] Verify both feed spellings

Record the initial status, redirect count and final media type for each path.
Pass if both reach an Atom feed with at most one redirect.

Acknowledged by generation 2. Held until the preview response rows arrive.

Fixture supplied at handoff (initial status, redirects, final media type)

| Path | Initial | Redirects | Final type |
|---|---:|---:|---|
| /feed | 301 | 1 | application/atom+xml |
| /feed/ | 200 | 0 | application/atom+xml |

Applied by generation 3. Both rows end in an Atom feed. The redirect counts of one and zero both pass. Switch approval stays with the operator.
