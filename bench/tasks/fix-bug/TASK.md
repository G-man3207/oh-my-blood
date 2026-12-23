A user of this library reports:

> In a long-running program, `db.search(...)` sometimes returns too few documents. It is always correct right after a restart. It seems to depend on which searches ran before: a search that should find documents where *either* of two things is true only finds those where *both* are. The same search in a fresh process finds everything.

Find the cause and fix it, and add a test to the existing test suite that fails without your fix. Don't change anything else.
