#!/bin/sh
# Runs Code Blue on a Sprite. The model address is the connector's gateway URL: it holds no key.
cd "$(dirname "$0")" || exit 1
export PYTHONPATH="$PWD/lib"
[ -f model_url ] && MODEL_URL="$(cat model_url)"
[ -f model ] && MODEL="$(cat model)"
[ -n "${MODEL_EXTRA:-}" ] || MODEL_EXTRA='{"reasoning":{"enabled":false}}'     # with reasoning on, the free model answered too late
export MODEL_EXTRA
export MODEL_URL MODEL="${MODEL:-nvidia/nemotron-3-ultra-550b-a55b:free,openrouter/free}" HOST=0.0.0.0 WARD_DIR="$PWD/ward3" OMP_NUM_THREADS=1
exec python3 server.py 8080
