# SQLite 3.42.0 FTS5 contentless-delete — Harbor task

A complete **Database Kernel · Feature Implementation · Expert** task package.
The solver receives the official SQLite 3.42.0 amalgamation and must add
contentless-delete FTS5 tables: contentless tables that support `DELETE`,
full-column `UPDATE`, `UPDATE ... FROM`, `REPLACE`, transactions, persistence
and large rowids without retaining the original column text.

## Contents

```text
instruction.md                 solver-facing task statement
task.toml                      Harbor 1.4 task configuration
environment/
  Dockerfile                   gcc:13-bookworm, offline build
  docker-compose.yaml          build.network=none, main.network_mode=none
  make_manifest.py             baseline SHA-256 manifest
  sqlite/                      official 3.42.0 amalgamation, Makefile, repro,
                               public tests/README.md
solution/
  fix.patch                    FTS5 delta from 3.42.0 to 3.43.0 (+ UPDATE FROM
                               nochange hunks), about 1,700 changed lines
  solve.sh                     applies the patch and installs reference tests
  tests/                       reference regression suite (run.sh + SQL)
tests/
  test.sh                      verifier entry point
  grade.py                     100-point executable rubric
  mutants/                     reference patch + two partial variants
RUBRIC.md                      correctness 55 / tests 15 / quality 10 /
                               scope 10 / style 10
BLOCKING_CRITERIA.md           build, sanitizer, core checks, protected files
SOURCES_AND_LICENSES.md        SQLite public domain and upstream provenance
LICENSE, LICENSE-DOCS.md       MIT (original code) / CC BY 4.0 (documentation)
evidence/                      sanitized Harbor results and verifier logs
```

## Verified results

Harbor 0.31.0, Docker 29.1.3, base image `gcc:13-bookworm`, run on 2026-12-30:

| Agent | Reward | Blocked | Correctness | Test quality | Scope | Code quality | Style |
|---|---:|---:|---:|---:|---:|---:|---:|
| oracle | 1.000 | 0 | 55 | 15 | 10 | 10 | 10 |
| nop | 0.000 | 1 | 1 | 0 | 10 | 10 | 7 |

The oracle applied the reference patch, installed the reference regression
suite, passed all 27 hidden checks, and passed the fixed, pristine-baseline and
two partial-variant regression-suite comparisons. The nop run was blocked by
the four core checks and the missing regression suite. The runtime container exposed only `lo`.

## Reproduce

```sh
harbor run -p . -a oracle
harbor run -p . -a nop
```

The oracle applies `solution/fix.patch`, installs the reference regression
suite, rebuilds `make local` and `make asan`, and runs the hidden checks. The
nop run leaves the baseline unchanged and must fail.

## Source and license

- SQLite 3.42.0: official amalgamation
  <https://sqlite.org/2023/sqlite-amalgamation-3420000.zip>, public domain.
- Reference: FTS5 implementation from the public-domain SQLite 3.43.0
  amalgamation, which introduced contentless-delete tables.
- Original task text, tests, grader and build files: MIT. Documentation:
  CC BY 4.0. Both permit AI training, evaluation, modification and
  redistribution.
- All test data is synthetic and created in memory or in temporary files.

See `SOURCES_AND_LICENSES.md` for the full provenance record.
