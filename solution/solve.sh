#!/bin/bash
set -euo pipefail

cd /app/sqlite
patch -p1 --forward < /solution/fix.patch
mkdir -p tests
cp /solution/tests/run.sh tests/run.sh
cp /solution/tests/positive.sql tests/positive.sql
cp /solution/tests/positive.out tests/positive.out
cp /solution/tests/bad_option.sql tests/bad_option.sql
cp /solution/tests/bad_subset.sql tests/bad_subset.sql
cp /solution/tests/bad_special.sql tests/bad_special.sql
chmod +x tests/run.sh
make local
make asan
