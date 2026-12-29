# SQLite 3.42.0 workspace

This directory contains the official SQLite 3.42.0 amalgamation:

- `sqlite3.c`, `sqlite3.h`, `sqlite3ext.h` — the complete SQLite library source.
- `shell.c` — the command-line shell.
- `LICENSE.md` — SQLite's public-domain notice.
- `Makefile` — local and AddressSanitizer builds.
- `repro/contentless_delete.sql` — a small script showing the requested
  contentless-delete behaviour. On unmodified 3.42.0 it stops at `CREATE`.

```sh
make local       # ./sqlite3-local
make asan        # ./sqlite3-asan  (AddressSanitizer)
./sqlite3-local :memory: < repro/contentless_delete.sql
```

FTS5 is enabled by the build flags. The build needs no network. The container
provides `gcc`, `make`, `python3`, `patch`, and standard Unix tools.

Add your regression suite under `tests/` (see `tests/README.md`). The suite is
part of the task and is graded.
