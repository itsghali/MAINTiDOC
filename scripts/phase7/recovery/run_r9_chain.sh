#!/usr/bin/env bash
# R9 reproducible experiment chain (isolated; one experiment-owned Ollama server at a time on 11435).
# Prerequisites: owner services stopped, maintidoc-r5 + maintidoc-ui-local stores running (capture only).
set -u
cd "$(dirname "$0")/../../.."
export PYTHONPATH="$PWD/src;$PWD/scripts/phase1"
P=".venv/Scripts/python.exe scripts/phase7/recovery/r9_compare.py"
L=data/phase7/s2/recovery/r9-model-comparison/chain.log
run(){ echo "### $*" >> "$L"; $P "$@" 2>&1 | grep -v "^MAINTIDOC" >> "$L"; }
if [ "${1:-}" = "--all" ]; then
  run capture
  run probe --model qwen --label qwen-f16
  run probe --model qwen --kv q8_0 --label qwen-kvq8
  run probe --model llama --label llama-f16
  run generate --model qwen --label qwen
  run generate --model llama --label llama
  for g in qwen llama; do for r in qwen llama; do run review --model $r --gen $g --label "$g-by-$r"; done; done
fi
run flow --model qwen --label qwen
run flow --model llama --label llama
run generate --model qwen --compact --label qwen-compact
run review --model qwen --gen qwen-compact --label qwen-compact-by-qwen
run generate --model qwen --kv q8_0 --label qwen-kvq8
run review --model qwen --kv q8_0 --gen qwen-kvq8 --label qwen-kvq8-by-qwen
run generate --model qwen --label qwen-run2
run generate --model qwen --think --label qwen-think --cases Q19_proc O2_orange O2p_orange Q27_prereq O1p_raid Q02_fr
run review --model qwen --gen qwen-think --label qwen-think-by-qwen
echo "### CHAIN DONE" >> "$L"
