#!/bin/bash
set -u

ROOT=$(cd "$(dirname "$0")/.." && pwd)
cd "$ROOT" || exit 2

make local >/tmp/contentless_ref_build.log 2>&1
if [ $? -ne 0 ]; then
  echo "build failed"
  tail -30 /tmp/contentless_ref_build.log
  exit 2
fi

BIN=./sqlite3-local
TMP=$(mktemp -d) || exit 2
trap 'rm -rf "$TMP"' EXIT
ok=1

"$BIN" :memory: < tests/positive.sql > "$TMP/positive.out" 2> "$TMP/positive.err"
rc=$?
if [ $rc -ne 0 ]; then
  echo "positive regression test failed (rc=$rc)"
  cat "$TMP/positive.err"
  ok=0
fi
if ! diff -u tests/positive.out "$TMP/positive.out"; then
  echo "positive regression output mismatch"
  ok=0
fi

for name in bad_option bad_subset bad_special; do
  if "$BIN" :memory: < "tests/$name.sql" > "$TMP/$name.out" 2> "$TMP/$name.err"; then
    echo "negative regression test unexpectedly succeeded: $name"
    ok=0
  fi
done

if [ $ok -eq 1 ]; then
  echo "reference contentless-delete tests passed"
  exit 0
fi
exit 1
