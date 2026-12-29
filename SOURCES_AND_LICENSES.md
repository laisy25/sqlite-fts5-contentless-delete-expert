# Sources, provenance, and licenses

## Base source

- Project: SQLite 3.42.0, official amalgamation.
- Archive: `sqlite-amalgamation-3420000.zip` from
  <https://sqlite.org/2023/sqlite-amalgamation-3420000.zip>.
- Archive SHA-256:
  `1cc824d0f5e675829fa37018318fda833ea56f7e9de2b41eddd9f7643b5ec29e`.
- Shipped `sqlite3.c` SHA-256:
  `d6fd08f425763673846a6b7f3635c1e73d8d66d575585460c9bf62ea814f1230`.
- `SQLITE_SOURCE_ID`:
  `2023-05-16 12:36:15 831d0fb2836b71c9bc51067c49fee4b8f18047814f2ff22d817d25195cf350b0`.
- License: public domain. SQLite's own notice is included as
  `environment/sqlite/LICENSE.md`; see <https://sqlite.org/copyright.html>.
  The amalgamation, headers, shell and any upstream changes remain under the
  public-domain status; this package does not relicense them.

## Reference implementation

The reference patch in `solution/fix.patch` applies the FTS5 implementation
from the official SQLite 3.43.0 amalgamation to the 3.42.0 amalgamation. It
also carries the small `sqlite3_vtab_nochange()` / `UPDATE ... FROM` changes
that the same feature depends on.

- Archive: `sqlite-amalgamation-3430000.zip` from
  <https://sqlite.org/2023/sqlite-amalgamation-3430000.zip>.
- Archive SHA-256:
  `bb5849ae4d7129c09d20596379a0b3f7b1ac59cf9998eba5ef283ea9b6c000a5`.
- 3.43.0 `SQLITE_SOURCE_ID`:
  `2023-08-24 12:36:59 0f80b798b3f4b81a7bb4233c58294edd0f1156f36b6ecf5ab8e83631d468778c`.
- Relevant public check-ins in the SQLite Fossil repository (also mirrored at
  <https://github.com/sqlite/sqlite>):
  - `6788c7b7c003` — begin adding support for deleting rows from contentless
    FTS5 tables;
  - `d23f21037711` — use a hash table for tombstone rowids;
  - `b92669db7361` — support ordinary `DELETE` statements;
  - `b184c91076dd` — support `REPLACE` statements;
  - `0dac350f3c41` — store large tombstone hash tables in multiple records;
  - `2cccced14054` — handle insert-then-delete in one transaction;
  - `d05bf0fe617e` — fix problems with contentless-delete tables;
  - `2159292ce075` — integrate contentless delete with auto-merge;
  - `24730de8d14e`, `3f874b58fbfd` — the `deletemerge` option;
  - `be3ab76bfb35`, `786a9dcf5dda` — make `sqlite3_vtab_nochange()` work with
    `UPDATE ... FROM` and use it for contentless-delete updates.
- The patch is the FTS5 delta between the two releases plus those
  `UPDATE ... FROM` hunks. It therefore also contains the small FTS5 fixes and
  the FTS5 `deletemerge` option that shipped in 3.43.0. Hidden checks only
  require the public behaviour stated in `instruction.md`; they do not require
  the reference's internal tombstone or shadow-table layout.
- No unrelated SQLite feature (for example the 3.43.0 date/time or query
  planner changes) is part of the reference patch.

## Added material and licenses

The following are original to this task package:

- `instruction.md`, `RUBRIC.md`, `BLOCKING_CRITERIA.md`, this file,
  `README.md`;
- the hidden checker `tests/grade.py`, the verifier entry point
  `tests/test.sh`, and the two mutation patches under `tests/mutants/`;
- the solver workspace `README.md`, `tests/README.md`,
  `repro/contentless_delete.sql`, and the `Makefile`;
- the reference regression suite under `solution/tests/`.

They are offered under:

- **MIT** for code, tests, build scripts and grader logic. The MIT license
  permits use, copying, modification, distribution and sublicensing,
  including for AI model training, evaluation and derivative works.
- **CC BY 4.0** for the task text and documentation. CC BY 4.0 permits
  adaptation and redistribution, including for AI training and evaluation,
  with attribution.

All test databases are created at run time from synthetic strings. No
production data, credentials, personal information, paid material, or
third-party code other than SQLite is included.

## Reproducing the provenance checks

```sh
sha256sum sqlite-amalgamation-3420000.zip
# 1cc824d0f5e675829fa37018318fda833ea56f7e9de2b41eddd9f7643b5ec29e
sha256sum environment/sqlite/sqlite3.c
# d6fd08f425763673846a6b7f3635c1e73d8d66d575585460c9bf62ea814f1230
grep 'define SQLITE_SOURCE_ID' environment/sqlite/sqlite3.c
```
