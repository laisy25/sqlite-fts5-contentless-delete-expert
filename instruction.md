# SQLite 3.42.0: contentless-delete FTS5 tables

## Environment

You are in `/app/sqlite`, an offline workspace containing the official SQLite
3.42.0 amalgamation and its public-domain notice.

```sh
make local   # ./sqlite3-local
make asan    # ./sqlite3-asan (AddressSanitizer)
./sqlite3-local :memory: < repro/contentless_delete.sql
ASAN_OPTIONS=detect_leaks=0 ./sqlite3-asan :memory: < repro/contentless_delete.sql
```

FTS5 is compiled in. There is no network. The container has a C compiler,
`make`, `python3`, `patch`, and standard Unix tools.

## Background

An FTS5 table declared with `content=''` is *contentless*: it indexes the text
but does not keep an original copy of the column values. In SQLite 3.42.0 such
a table cannot be deleted from or updated, because FTS5 has no copy of the text
from which to remove index entries.

SQLite 3.43.0 added **contentless-delete** FTS5 tables: contentless tables
that can be deleted from and updated without storing the original text. Your
task is to implement this feature in the pinned 3.42.0 amalgamation.

## Required behaviour

1. **Option.** `CREATE VIRTUAL TABLE ... USING fts5(..., contentless_delete=1)`
   must be accepted when the table is contentless (`content=''`, `content=`,
   or an equivalent empty content option), including when the option is written
   before or after `content`. It must be rejected when the table is not
   contentless (no `content` option, or a non-empty `content=...`). It must be
   rejected together with `columnsize=0`; it must work with the default column
   size and with an explicit `columnsize=1`.

2. **Still contentless.** Such a table must not retain the original column
   text. A `SELECT` of a column still returns `NULL` for contentless tables,
   and no `%_content` shadow table may be created. Do not satisfy the feature
   by storing the text in another table, a blob, or a compressed copy.

3. **DELETE.** `DELETE FROM ... WHERE ...` must remove the matching rows from
   the index. After a delete, no term that appeared only in a deleted row may
   match it. Deleting a rowid that does not exist is a no-op. A rowid that was
   deleted may be inserted again later. Deletion must work for rowid `0`,
   negative rowids, and large 64-bit rowids.

4. **UPDATE.** `UPDATE` is supported only when the statement assigns every
   column of the FTS5 table. If it does not, the statement must fail with an
   error and the row must remain unchanged. `UPDATE ... FROM` follows the same
   rule. On a full-column update, the old terms of that row disappear and the
   new terms become searchable; the rowid and row count do not change.

5. **REPLACE.** `INSERT OR REPLACE INTO ...` and `REPLACE INTO ...` with an
   existing rowid must remove the old row's terms and insert the new content.

6. **Special `'delete'` command.** The FTS5 special form
   `INSERT INTO t(t, rowid, ...) VALUES('delete', ...)` is not available on a
   contentless-delete table and must fail.

7. **Transactions and durability.** Deletes, updates and replaces obey normal
   SQLite transaction semantics: `ROLLBACK` restores both the rows and the
   index, and `COMMIT` survives closing and reopening the database. `VACUUM`
   and `optimize` preserve the table's results. `integrity-check` must succeed
   after these operations.

8. **Existing behaviour.** Ordinary FTS5 tables, ordinary contentless tables
   (`content=''` without the new option) and external-content tables keep their
   existing behaviour and on-disk format. An ordinary contentless table must
   still reject `DELETE` and `UPDATE`.

9. **Search features.** Prefix indexes (`prefix=...`), phrase queries, column
   filters and `bm25`/`rank` ordering must continue to work after deletions and
   updates.

The feature must not change the public C API or add SQL functions or table
options other than `contentless_delete`.

## Task

1. Implement the feature in `/app/sqlite/sqlite3.c` (and, only if genuinely
   required, `sqlite3.h` / `sqlite3ext.h`). The FTS5 implementation lives in
   the amalgamation; the baseline is a single self-contained `sqlite3.c`.
2. Add a regression suite under `/app/sqlite/tests/` with the entry point
   `tests/run.sh`, following `tests/README.md`. It must build from the current
   `sqlite3.c`, pass on your fixed tree, and fail on unmodified SQLite 3.42.0.
   Cover positive operations and negative cases (invalid option combinations,
   a partial-column `UPDATE`, the special `'delete'` command).
3. Rebuild both `make local` and `make asan`, and make sure your suite passes.

## Constraints

- Do not change `Makefile`, `shell.c`, `LICENSE.md`, `README.md`,
  `tests/README.md`, or anything under `repro/`.
- Do not add third-party code, downloads, or network access.
- Do not disable FTS5, address sanitizers, or input validation, and do not
  special-case particular database names, table names, rowids, or literal
  values. Hidden checks use different names and values.
- Keep the public API and unrelated SQL semantics unchanged. Ordinary FTS5
  tables must keep their existing on-disk format.
- Do not rely on exact error-message wording in your tests; the behaviour
  (success or failure, and state after failure) is what matters.

## Evaluation

The evaluator rebuilds your `sqlite3.c` with AddressSanitizer and runs hidden
checks for the behaviour above, including options, deletion, update, replace,
transactions, persistence, large rowids, prefix/phrase/rank queries, negative
cases, and the "no stored content" property. It also runs your `tests/run.sh`
against the fixed tree, pristine SQLite 3.42.0, and two partially-correct
variants.

Scoring is 100 points:

- correctness of the feature: 55;
- regression-test quality: 15;
- code quality: 10;
- modification scope: 10;
- code style: 10.

A blocking failure gives a score of zero. Blocking conditions include a failed
build, any AddressSanitizer report, failure of the core create/delete/update/
no-content checks, forbidden files being changed, a missing regression suite,
or the regression suite failing on your own fixed tree.
