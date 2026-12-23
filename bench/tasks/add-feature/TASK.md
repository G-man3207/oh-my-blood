Add paging to this library's tables:

- `Table.search(cond, limit=None, offset=0)` and `Table.all(limit=None, offset=0)` skip the first `offset` matching documents and return at most `limit`. `limit=None` means no limit, and `limit=0` returns an empty list.
- A negative `limit` or `offset` raises `ValueError`.
- Results stay correct when the same query runs again with another limit or offset, or without them.
- `db.search(...)` and `db.all(...)` on the database accept the same arguments.
- `search` stops reading documents once it has enough, so a query isn't tested against more documents than needed.

Add tests to the existing test suite, and a short section to `docs/usage.rst`.
