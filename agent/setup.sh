#!/usr/bin/env bash
# Generates the long-context task and checks the grader: every untouched task must fail, every reference solution must pass.
# Needs Python 3.14 in /usr/lib/python3.14 (the long task is built from its asyncio source, which is not stored in this repo).
set -euo pipefail
cd "$(dirname "$0")"; export PYTHONDONTWRITEBYTECODE=1; bad=0
python3 tasks/b_feature/build_ref.py tasks/b_feature/repo/calc.py tasks/b_feature/ref/calc.py
python3 tasks/e_longctx/build.py tasks/e_longctx
# f_hard's reference has no tests of its own, which the grader asks of the agent, so a full hidden-test score counts here.
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
for t in a_bugfix b_feature c_tests d_refactor e_longctx f_hard; do
  rm -rf "$tmp/w"; cp -r "tasks/$t/repo" "$tmp/w"; [ "$t" = d_refactor ] && rm "$tmp/w/shop/db.py"; cp -r "tasks/$t/ref/." "$tmp/w/"
  python3 grade.py "$t" "tasks/$t/repo" | grep -q '"passed": false' && base=ok || { base=WRONG; bad=1; }
  python3 grade.py "$t" "$tmp/w" | grep -Eq '"passed": true|"score": 1.0' && ref=ok || { ref=WRONG; bad=1; }
  echo "$t: untouched fails $base, reference passes $ref"
done
exit $bad
