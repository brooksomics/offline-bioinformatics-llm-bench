# Security

## This runs code written by a model

The coding tasks execute whatever Python the model returns, inside the macOS sandbox (`sandbox-exec`). `grading.py` blocks:

- the network, writing files, and reading your home folder or this repo
- starting or signaling other programs, including asking macOS to open an app
- reading the environment, where an API key might be

Each run stops after 20 seconds. `tests/test_sandbox.py` tries each of these except opening an app. An earlier version
missed that one, and a review got out through it. There is no sandbox on other systems, so the coding tasks do not run
there.

**This limits damage from a careless answer. It is not a defense against a determined attacker.** Memory use is not
limited, files outside your home folder can be read, and Apple calls `sandbox-exec` deprecated. For a model you don't
trust, use a separate user account or a virtual machine.

## What it reads

- `OPENROUTER_API_KEY`, from the environment only, and only for model names starting with `openrouter/`.
  Nothing loads `.env` for you. `uv run --env-file .env bench.py ...` does. It is gitignored; `.env.example` is the template.

## What it sends, and where

- To LM Studio on `localhost:1234`: the questions.
- To OpenRouter, only for `openrouter/` models: the same questions. They contain no personal data.
- `scripts/check_key.py` runs `bcftools` and `Rscript` locally. Nothing else leaves the machine.

## What it changes

- `bench.py` and `lookup.py` start LM Studio's server and unload whatever model is loaded.
- `scripts/effort_copy.py` writes a copy of a model under `~/.lmstudio/models/effort/`. It copies what links point to,
  so the original is never edited.

## What is never committed

`.env`, `*.log` and `notes/` (private working notes). A `forbid-local-state` pre-commit hook rejects them if staged,
`gitleaks` runs on every commit and over full history in CI, and `scripts/firewall_scan.py` blocks absolute home paths,
personal email addresses and key-shaped assignments. Locally it also applies a private denylist kept outside the repo;
the terms are not published, only the scanner.

## Rotating credentials

Create a new key at <https://openrouter.ai/settings/keys>, put it in `.env`, and delete the old key there. Cost caps live
on the key, so set one.

## Reporting

Open an issue, or email the address on the author's GitHub profile if it is sensitive.
