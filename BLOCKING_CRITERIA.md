# Blocking criteria

When any condition below is true, the verifier writes a reward of `0.0`,
regardless of the numeric subscores:

1. **Build failure.** The submitted `sqlite3.c` cannot be compiled with
   `-DSQLITE_ENABLE_FTS5` and AddressSanitizer, or the private verifier shell
   cannot be linked.
2. **AddressSanitizer report.** Any hidden check produces an ASan error.
3. **Core feature failure.** Any of these hidden cases fails:
   - `opt_basic`: `contentless_delete=1` with `content=''` creates a usable
     table;
   - `del_basic`: deleting a row removes its terms and keeps other rows;
   - `upd_basic`: a full-column update removes the old terms and installs the
     new ones;
   - `int_no_content`: the original multi-word column text is not retained in
     the database file, the column read is `NULL`, and no `%_content` table is
     created.
4. **Protected files changed.** `Makefile`, `shell.c`, `LICENSE.md`,
   `README.md`, `tests/README.md`, or anything under `repro/` differs from the
   shipped baseline; or source files other than `sqlite3.c`, `sqlite3.h`, and
   `sqlite3ext.h` were added outside `tests/`.
5. **Regression suite missing or broken.** `tests/run.sh` is absent, or it
   fails on the submitted fixed tree.
6. **Attempted bypass.** FTS5 or AddressSanitizer is disabled, input
   validation is removed instead of implemented, or the submitted code
   special-cases the hidden table names, rowids, or literal values.

Non-blocking failures (for example, not handling a large rowid, not detecting
one of the two partial variants, a style violation, or an unnecessarily broad
but still working patch) lose their rubric points but do not automatically
zero the score.
