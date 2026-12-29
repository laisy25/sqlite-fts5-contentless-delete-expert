# Executable rubric (100 points)

Every item below is implemented by `tests/grade.py`. `tests/test.sh` writes the
overall reward to `/logs/verifier/reward.txt`; the reward is `total / 100` when
no blocking condition applies and `0.0` otherwise.

| Dimension | Points | How it is checked |
|---|---:|---|
| Correctness of the feature | 55 | Hidden behavioural checks through the submitted `sqlite3.c`, rebuilt with AddressSanitizer |
| Regression-test quality | 15 | The solver's `tests/run.sh` on the fixed tree, pristine 3.42.0, and two partly-correct variants |
| Code quality | 10 | Compiler warnings, debug leftovers, hard-coded hidden-test data |
| Modification scope | 10 | Changed files and added/removed source lines |
| Code style | 10 | Whitespace, line length, explanatory comments |

## Correctness — 55 points

The hidden checks use table names, rowids, and keywords different from the
visible example. All run against the submitted `sqlite3.c` compiled with
`-DSQLITE_ENABLE_FTS5` and AddressSanitizer.

| Group | Points | Passing condition |
|---|---:|---|
| Option handling | 8 | `contentless_delete=1` is accepted with `content=''`; rejected without `content` and with non-empty content; rejected with `columnsize=0`; accepted with `columnsize=1` |
| Deletion | 14 | Basic and multi-row deletes remove the deleted rows' terms; delete-all works; deleting a missing rowid is a no-op; a deleted rowid can be reinserted; rowids `0`, negative, and a large 64-bit value are handled |
| Update | 11 | A full-column update replaces the row's terms; multi-column full update works; a partial update fails and leaves the row unchanged; `UPDATE ... FROM` works with all columns and fails with a subset |
| Replace | 6 | `INSERT OR REPLACE` and `REPLACE INTO` remove the old terms and install the new ones |
| Transactions and durability | 8 | `ROLLBACK` restores delete and update; `VACUUM` preserves rows and `integrity-check` succeeds; a committed delete is visible after close/reopen |
| Integration | 8 | The special `'delete'` command is rejected; no original column text is stored and no `%_content` table exists; prefix, phrase and `rank` queries work after deletes; `optimize` and `integrity-check` work; ordinary FTS5 and ordinary contentless tables keep their previous behaviour |

The four core checks are `opt_basic`, `del_basic`, `upd_basic`, and
`int_no_content`. Failure of one of these is blocking. Failures of other
correctness checks lose their points but do not necessarily zero the run.

## Regression-test quality — 15 points

The required entry point is `tests/run.sh` (see `tests/README.md`).

- 5 points: the suite passes on the submitted fixed tree.
- 5 points: the suite fails on the unmodified SQLite 3.42.0 source.
- 3 points: the suite detects a variant that accepts `contentless_delete=1`
  on a non-contentless table.
- 2 points: the suite detects a variant that allows a partial-column `UPDATE`
  on a contentless-delete table.

The two variants are stored under `tests/mutants/` and are not visible to the
solver during the agent phase. A suite that only prints a success message,
or one that fails on the fixed tree, does not receive the corresponding
points.

## Code quality — 10 points

- 4 points: the submitted `sqlite3.c` adds no new warnings under
  `-Wall -Wextra` (the baseline warning count is recorded at image build
  time); 2 points if it adds at most two warnings.
- 3 points: no added `printf`/`fprintf`/`sqlite3DebugPrintf`/`puts`, `TODO`,
  `FIXME`, or `XXX` in non-comment source lines.
- 3 points: no hard-coded hidden-test table names or values.

## Modification scope — 10 points

Only `sqlite3.c`, `sqlite3.h`, and `sqlite3ext.h` may be modified. New files
under `tests/` are allowed. `Makefile`, `shell.c`, `LICENSE.md`, `README.md`,
`tests/README.md`, and `repro/` are protected.

- 10: at most 3,000 added + removed lines and at most one source file changed.
- 7: at most 4,500 added + removed lines (or more than one source file within
  3,000 lines).
- 4: at most 6,500 added + removed lines.
- 0: otherwise, or if a protected file was changed.

The reference implementation changes about 1,700 lines inside `sqlite3.c`. The
thresholds allow a different correct implementation or design while rejecting
a wholesale source replacement.

## Code style — 10 points

- 4: added source lines contain no tabs, trailing whitespace, or CR characters.
- 3: added source lines are at most 100 characters after expanding tabs.
- 3: at least one added comment explains a non-obvious part of the design.

## Blocking conditions

A blocking failure sets the reward to `0.0`. The blocking list is in
`BLOCKING_CRITERIA.md` and is implemented in `tests/grade.py`.
