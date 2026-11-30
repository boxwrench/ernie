#!/usr/bin/env bash
# Unity grader, run on the machine with the editor (Nautilus). After the arm ends:
#   UNITY=/path/to/Unity bash check_unity.sh inventory|puzzle <projectPath>
# Copies the hidden tests in, runs the test runner in batchmode, prints pass/fail counts from the NUnit XML.
set -u
H="$(cd "$(dirname "$0")" && pwd)"; T=$1; P="$(realpath "$2")"; U="${UNITY:?set UNITY to the editor binary}"
D="$P/Assets/Tests/Hidden"; mkdir -p "$D"
case $T in
  inventory) cp "$H/InventoryTests.cs" "$H/Bench.Hidden.Tests.asmdef" "$D/"; PLAT=EditMode;;
  puzzle)    cp "$H/PuzzleProbe.cs" "$H/Bench.Hidden.PlayTests.asmdef" "$D/"; PLAT=PlayMode
             [ -x "$P/Build/Puzzle.x86_64" ] && echo "PASS player build exists" || echo "FAIL player build exists";;
esac
X="$P/hidden_$T.xml"
"$U" -batchmode -nographics -projectPath "$P" -runTests -testPlatform $PLAT -testResults "$X" -logFile "$P/hidden_$T.log"
echo "exit $?"
python3 - "$X" <<'PY'
import sys, xml.etree.ElementTree as ET
r = ET.parse(sys.argv[1]).getroot()
for tc in r.iter('test-case'):
    print(('PASS ' if tc.get('result') == 'Passed' else 'FAIL ') + tc.get('fullname'))
print(r.get('passed'), '/', r.get('total'), 'passed')
PY
