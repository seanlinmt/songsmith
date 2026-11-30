#!/usr/bin/env bash
set -uo pipefail

cd "$(dirname "$0")/../.."

export OPENSPEC_TELEMETRY=0
export DO_NOT_TRACK=1
OPENSPEC_BIN="${OPENSPEC_BIN:-openspec}"

fail=0

run_step() {
  local name="$1"
  shift
  if "$@"; then
    echo "step: PASS - $name"
  else
    echo "step: FAIL - $name"
    fail=1
  fi
}

pinned="$(cat openspec/tools/openspec.version)"
actual="$("$OPENSPEC_BIN" --version 2>/dev/null || true)"
if [ "$actual" = "$pinned" ]; then
  echo "step: PASS - version $pinned"
else
  echo "step: FAIL - version mismatch: installed '$actual', pinned '$pinned'"
  fail=1
fi

for dir in openspec/changes/*/; do
  name="$(basename "$dir")"
  [ "$name" = "archive" ] && continue
  if [ -d "$dir/specs" ]; then
    run_step "validate change $name" "$OPENSPEC_BIN" validate "$name" --strict --no-interactive
  fi
done

run_step "validate base specs" "$OPENSPEC_BIN" validate --specs --strict --no-interactive
run_step "semantic lint" python3 openspec/tools/spec_lint.py --root . --all

gate="openspec/tools/scripts/open_questions_gate.py"
if [ -f "$gate" ]; then
  run_step "open questions (advisory)" python3 "$gate" --root . --all --advisory
else
  echo "step: SKIP - open questions (gate script not present)"
fi

if [ "$fail" -eq 0 ]; then
  echo "spec gates: PASS"
else
  echo "spec gates: FAIL"
fi
exit "$fail"
