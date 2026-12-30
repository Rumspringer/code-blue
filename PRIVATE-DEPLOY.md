# Running and deploying Code Blue privately

This bundle contains no API keys and no model/connector URLs. The game never
reads or sends a key: the model address is supplied by you at run/deploy time
and stored only on the machine that runs the game.

## Run locally (doctor asleep, no model, no network needed)
    python3 -m pip install numpy
    python3 build.py            # rebuilds index.html and preview.html from web/
    python3 server.py 8080      # then open http://127.0.0.1:8080/
`preview.html` also works on its own as a single offline file (no AI).

## Run locally with a model
    MODEL_URL=<your chat-completions URL> MODEL=<model id[,model id]> python3 server.py 8080
Keep that URL out of version control and out of any published copy.

## Deploy privately to a Fly.io Sprite
    sh deploy.sh <your chat-completions URL>
- The Sprite address stays private (Fly sign-in required) unless you
  explicitly set PUBLIC=1. Do not set PUBLIC=1 for a private deployment.
- deploy.sh writes the model URL to a `model_url` file on the Sprite only;
  it is not part of this bundle and must never be committed or published.
- `SKIP_MODEL=1 sh deploy.sh` deploys with the doctor asleep (no model).
- Optional: ORG=<fly org>, NAME=<sprite name>, MODEL=<ids>, PRACTICE=<nights>.

## Tests
    python3 -m unittest test_game    # stub model only; node needed for page tests
