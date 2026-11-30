#!/usr/bin/env bash
# Godot grader: copies the hidden tests into <workdir>/game/tests/ (after the arm ends) and runs one headless.
#   GODOT=/path/to/godot bash check_godot.sh controller|game|pagoda <workdir>
# Writes <workdir>/godot_checks.json and godot_test.log. Any "SCRIPT ERROR" in the log is reported as a failed check.
set -u
H="$(cd "$(dirname "$0")" && pwd)"; T=$1; W="$(realpath "$2")"; G="${GODOT:-godot}"
mkdir -p "$W/game/tests" && cp "$H/tests/test_$T".{gd,tscn} "$W/game/tests/"
"$G" --headless --path "$W/game" --import >/dev/null 2>&1  # first import so resources resolve
timeout 900 "$G" --headless --fixed-fps 60 --path "$W/game" "res://tests/test_$T.tscn" -- "$W/godot_checks.json" > "$W/godot_test.log" 2>&1
echo "exit $?"; grep -E "^(PASS|FAIL)|passed$" "$W/godot_test.log"
n=$(grep -c "SCRIPT ERROR" "$W/godot_test.log"); echo "SCRIPT ERROR lines: $n"
