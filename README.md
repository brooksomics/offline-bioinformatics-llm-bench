# offline-bioinformatics-llm-bench

Which open model should a bioinformatician keep on a laptop for when there is no wifi?

This scores local models in [LM Studio](https://lmstudio.ai) on questions with known answers, so the choice comes from a
number and can be repeated when new models come out.

- **Coding (10 tasks):** the model writes a bioinformatics function (variant normalization, UMI dedup, liftover...). It
  passes only if it matches `reference.py` on every hidden input.
- **General (12 questions):** probability, file formats, scheduling, a messy sample sheet. Each has one numeric answer,
  accepted within 1%.
- **Offline lookups (32 questions):** 24 facts about genes, formats and tools, plus 8 about things that don't exist, to
  see whether the model admits it doesn't know.

**Result, December 2026, on a 48 GB M4 Pro:** Muse-Glimmer-1.5-30B at *medium* effort got all 66 coding and general
answers right over three passes, in about two minutes each. At its default effort it was slower and scored lower.
Qwen4-35B-A3B was better at lookups. Full tables, bugs and caveats: [docs/RESULTS.md](docs/RESULTS.md).

## Run

Needs a Mac (the grader uses the macOS sandbox), Python 3.12 or later, and LM Studio with its `lms` command.

```bash
lms get <Hugging Face URL> -y           # download a candidate
python3 bench.py <model> [<model> ...]  # names from `lms ls`
python3 lookup.py <model>               # the offline lookup test
```

It unloads whatever model is loaded. Every reply is saved to `results/` as it arrives, so if a run stops, run the same
command again and it picks up from there. Don't open or quit the LM Studio app during a run, since that can restart the
engine. To test a model from scratch, delete its files in `results/` first.

To compare with a hosted model, prefix its OpenRouter name, e.g. `openrouter/meta/muse-ember-1.1`, and set
`OPENROUTER_API_KEY`. That sends the questions to OpenRouter and costs a few cents.

## How the winner is chosen

Fixed before any model was scored:

1. Score = average of the coding % and the general %.
2. Start with one pass. If the top two are within 10 points, add two more (`--repeats 3`).
3. Among models within 5 points of the top score, the fastest per answer wins.

## Two traps

**The effort setting may do nothing.** Add `@low`, `@medium` or `@high` to a model's name to set its reasoning effort. LM
Studio reads the levels a model supports from a definition that comes with its own catalog entry, and weights downloaded
straight from Hugging Face may not have one. LM Studio 0.4.32 then answers at the default level and notes the problem only
in its server log. That happened to both models here. With the model loaded, check:

```bash
python3 -m scripts.effort_check <model>   # same hash = same setting
```

If the hashes match, make a copy of the model with a different default level. On a Mac it takes no extra disk space:

```bash
python3 -m scripts.effort_copy ~/.lmstudio/models/<publisher>/<model folder> medium
```

**Give models the same time, not the same tokens.** `--max-tokens` defaults to 12,000, about 14 minutes for a model
writing 14 tokens per second. For one writing 40, use `--max-tokens 36000 --workers 1`. Only cut-off answers are asked
again.

## What's here

```
bench.py       load a model, ask everything, save, score, pick
lookup.py      the offline lookup test and its grader
tasks.py       the 22 coding and general questions
reference.py   the coding answer key
grading.py     decides right or wrong; runs model-written code in a sandbox
results/       every answer from every model, and the tables' only source
scripts/       effort_check, effort_copy, results_table, explain_misses, check_key, firewall_scan
```

## Is the answer key right?

`scripts/check_key.py` compares three of the ten coding answers with outside tools: `bcftools norm`, R's `p.adjust`, and
a plain recursion for affine alignment. All 270 cases agree. The other seven rest on hand-worked tests, plus two strong
models that reached the same answers. Lookup answers come from Ensembl, UniProt, the SAM and VCF specifications and each
tool's manual.

## Test

```bash
uv sync && uv run pytest
```

[SECURITY.md](SECURITY.md) covers what the code runs, sends and never commits.

Built with [Claude Code](https://claude.com/claude-code). The answers are public now, so future models may have seen them.

## License

MIT.
