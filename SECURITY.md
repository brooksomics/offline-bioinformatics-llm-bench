# Security

## This runs code written by a model

The coding tasks execute whatever Python the model returns. `grading.py` runs it with macOS `sandbox-exec`: no network,
no file writes, no reads from your home folder, an empty environment, and a 20-second limit. `tests/test_grading.py`
checks those blocks hold. There is no sandbox on other systems, so the coding tasks do not run there.

The sandbox limits damage from a careless answer. It is not a defense against a determined attacker.

## What it reads

- `OPENROUTER_API_KEY`, from the environment only, and only for model names starting with `openrouter/`.
  `.env` is gitignored; `.env.example` is the template.

## What it sends, and where

- To LM Studio on `localhost:1234`: the questions.
- To OpenRouter, only for `openrouter/` models: the same questions. They contain no personal data.
- `scripts/check_key.py` runs `bcftools` and `Rscript` locally. Nothing else leaves the machine.

## What it changes

- `bench.py` and `lookup.py` start LM Studio's server and unload whatever model is loaded.
- `scripts/effort_copy.py` writes a copy of a model under `~/.lmstudio/models/effort/`. It never edits the original.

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
