# Verification evidence

## Environment

- Harbor 0.31.0, run through the local `clawhunt-env` wrapper.
- Docker 29.1.3, WSL Ubuntu 24.04.
- Base image `gcc:13-bookworm` (pre-pulled; image build uses
  `build.network: none`, and the runtime container uses `network_mode: none`).
- SQLite 3.42.0 official amalgamation, archive SHA-256
  `1cc824d0f5e675829fa37018318fda833ea56f7e9de2b41eddd9f7643b5ec29e`.
- Reference patch: FTS5 implementation from the public-domain SQLite 3.43.0
  amalgamation, plus three `UPDATE ... FROM` / `sqlite3_vtab_nochange()` hunks.

## Harbor runs (2026-12-30, Asia/Shanghai)

```sh
harbor run -p task -a oracle --job-name sqlite-contentless-oracle3 -n 1
harbor run -p task -a nop    --job-name sqlite-contentless-nop2    -n 1
```

| Run | Reward | Blocked | Correctness | Test quality | Scope | Code quality | Style |
|---|---:|---:|---:|---:|---:|---:|---:|
| oracle | 1.000 | 0 | 55 | 15 | 10 | 10 | 10 |
| nop | 0.000 | 1 | 1 | 0 | 10 | 10 | 7 |

The oracle applied `solution/fix.patch`, installed the reference regression
suite, rebuilt `make local` and `make asan`, passed all 27 hidden checks, and
passed the regression-suite checks against the fixed tree, pristine 3.42.0 and
the two partial variants. The nop run left the source unmodified and was
blocked by the four core checks plus the missing regression suite. In both
runs the runtime container had only the `lo` interface.

Raw files:

- `harbor/oracle/result.json` and `harbor/oracle/verifier/reward.json`,
  `report.json`, `test-stdout.txt`
- `harbor/nop/result.json` and `harbor/nop/verifier/reward.json`,
  `report.json`, `test-stdout.txt`

## Independent reproduction before packaging

The same feature was checked on the local build before the Harbor run:

- Unmodified 3.42.0: `CREATE ... contentless_delete=1` fails with
  `unrecognized option: "contentless_delete"`.
- Reference tree: delete, update, `UPDATE ... FROM`, replace, rollback,
  reopen, `VACUUM`, rowid `0`/negative/64-bit, prefix/phrase/rank,
  `optimize`, `integrity-check` and the "no original text in the database"
  marker check all behave as specified.
- Reference diff: 1,466 added and 278 removed lines in `sqlite3.c` (1,744
  lines total).
