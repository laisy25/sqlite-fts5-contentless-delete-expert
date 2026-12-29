#!/bin/bash
set -uo pipefail

mkdir -p /logs/verifier
rm -f /logs/verifier/reward.txt /logs/verifier/reward.json

python3 /tests/grade.py
rc=$?

# Never leave the verifier without a reward file, even if grade.py crashed.
if [ ! -s /logs/verifier/reward.json ] && [ ! -s /logs/verifier/reward.txt ]; then
  echo 0 > /logs/verifier/reward.txt
  printf '{"reward": 0.0}\n' > /logs/verifier/reward.json
fi

exit 0
