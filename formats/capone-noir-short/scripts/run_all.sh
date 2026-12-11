#!/usr/bin/env bash
# Full pipeline after the narration takes exist: clean-up pass, assembly, then the one-command build.
set -euo pipefail
cd "$(dirname "$0")/.."
while pgrep -f "python synth.py" >/dev/null; do sleep 10; done
need=$(python3 -c "import json; print(len(json.load(open('voice/spec.json'))))"); n=$(ls voice/perf/[0-9]*.wav | wc -l); [ "$n" -eq "$need" ] || { echo "only $n/$need lines"; exit 1; }
echo "== polish"; (cd voice && PYTHONPATH=../../voice-clone/shim HF_HUB_DISABLE_XET=1 HF_HUB_OFFLINE=1 ../../.venv-voice/bin/python polish.py 2>&1 | grep --line-buffered -E "^polish|^groups|^line|POLISHDONE|Error|Traceback")
echo "== assemble"; (cd voice && ../../.venv-voice/bin/python assemble.py)
echo "== build"; ../.venv-voice/bin/python scripts/build.py
echo PIPELINE DONE
