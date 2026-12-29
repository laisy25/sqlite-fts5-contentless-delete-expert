# Regression suite

Put your regression tests under this directory and provide an executable
entry point `tests/run.sh`.

Requirements:

1. `tests/run.sh` is run from the repository root (`/app/sqlite`).
2. It must build against the current `sqlite3.c` (for example with
   `make local` or by invoking `gcc` itself). Do not assume a prebuilt binary.
3. On a correct implementation it must exit with status 0.
4. On the unmodified SQLite 3.42.0 source it must exit with a non-zero status.
5. It must cover both positive behaviour (insert/search/delete/update/replace,
   transactions) and negative behaviour (invalid option combinations, partial
   UPDATE, the special `'delete'` command). The evaluator also runs your suite
   against partially-correct variants that differ in one such check.
6. It must run offline and finish well within a few minutes.

The evaluator runs the suite on the submitted tree, on a pristine 3.42.0 tree,
and on two variants derived from a reference implementation. A suite that
prints a success message without exercising the feature scores poorly.
