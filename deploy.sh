#!/bin/sh
# Run on a computer where `fly auth login` is done.   sh deploy.sh CONNECTOR_CHAT_URL
# Optional: ORG=your-org  NAME=code-blue  MODEL=comma,separated,ids   SKIP_MODEL=1 (no model: the doctor stays asleep on its starter sheet)
#           SERVICE=http (the first Sprite already has a service of that name on port 8080; a second name clashes with it)
#           PRACTICE=4 (nights against scripted biters first, up to 6 questions each)   PUBLIC=1 (opens the address to anyone)
# The address stays PRIVATE unless PUBLIC=1: only people in your Fly organization can open it, signed in to Fly.
# Same fly commands as ../game/deploy.sh, which were read off docs.fly.io/flyctl on Dec 29 2026. NOT yet run against a real Sprite. It stops at the first error.
set -eu
cd "$(dirname "$0")"
URL="${1:-}"
[ -n "$URL" ] || [ "${SKIP_MODEL:-}" = 1 ] || { echo "give the connector chat URL, ending /v1/chat/completions, or SKIP_MODEL=1"; exit 1; }
[ "${SKIP_MODEL:-}" = 1 ] && URL=""
MODEL="${MODEL:-nvidia/nemotron-3-ultra-550b-a55b:free,openrouter/free}"
S="${NAME:-code-blue}"; O="${ORG:+-o $ORG}"          # every fly command goes to the org you name, if you name one
FILES="engine.py rules.py body.py body.json book.py twin.py model.py doctor.py game.py server.py practice.py gate.py rules.json starter.json orbium.json gate_cases.json index.html start.sh LICENSE"
for f in $FILES; do [ -f "$f" ] || { echo "missing $f (python3 build.py makes index.html)"; exit 1; }; done
fly sprites create $O "$S" --skip-console || fly sprites exec $O -s "$S" -- true   # a rerun finds it already there
chmod 644 $FILES                                     # the sprite user could not read owner-only uploads
UP=""; for f in $FILES; do UP="$UP --file $f:/var/tmp/code-blue/$f"; done
fly sprites exec $O -s "$S" $UP -- sh -c 'set -e; mkdir -p "$HOME/code-blue"; cp /var/tmp/code-blue/* "$HOME/code-blue/"; cd "$HOME/code-blue"; PYTHONPATH="$PWD/lib" python3 -c "import numpy" 2>/dev/null || python3 -m pip install --target lib numpy'
DIR="$(fly sprites exec $O -s "$S" --no-stdin -- sh -c 'printf %s "$HOME/code-blue"')"
printf '%s' "$URL" | fly sprites exec $O -s "$S" --stdin -- sh -c 'cat > "$HOME/code-blue/model_url"'
printf '%s' "$MODEL" | fly sprites exec $O -s "$S" --stdin -- sh -c 'cat > "$HOME/code-blue/model"'
# One real question through the connector: the doctor writes its standing orders. Nothing is started or made public if the model stays silent.
if [ -n "$URL" ]; then
fly sprites exec $O -s "$S" --no-stdin -- sh -c 'cd "$HOME/code-blue" && PYTHONPATH="$PWD/lib" MODEL_URL="$(cat model_url)" MODEL="$(cat model)" MODEL_EXTRA="{\"reasoning\":{\"enabled\":false}}" OMP_NUM_THREADS=1 python3 -c "import doctor; g=doctor.Doctor(\"ward3\"); ok=g.write_orders(lambda q: print(q[\"who\"], q[\"text\"])); print(\"standing orders written by\", g.disk.load(\"orders.json\", {})[\"by\"]); raise SystemExit(0 if ok else 1)"' || { echo "the model gave no usable answer; stopped before starting anything"; exit 1; }
[ -z "${PRACTICE:-}" ] || fly sprites exec $O -s "$S" --no-stdin -- sh -c "cd \"\$HOME/code-blue\" && PYTHONPATH=\"\$PWD/lib\" MODEL_URL=\"\$(cat model_url)\" MODEL=\"\$(cat model)\" WARD_DIR=ward3 OMP_NUM_THREADS=1 python3 practice.py $((PRACTICE))" || echo "practice stopped early; going on"
fi
fly sprites services register $O -s "$S" "${SERVICE:-web}" --port 8080 -- sh "$DIR/start.sh"
n=0; until fly sprites exec $O -s "$S" --no-stdin -- python3 -c "import urllib.request;urllib.request.urlopen('http://127.0.0.1:8080/api/doctor',timeout=5)"; do n=$((n+1)); [ $n -lt 20 ] || { echo "the service did not start; nothing made public"; exit 1; }; sleep 3; done
if [ "${PUBLIC:-}" = 1 ]; then fly sprites config update $O "$S" --url-auth public; else fly sprites config update $O "$S" --url-auth sprite; fi
fly sprites url $O -s "$S"
