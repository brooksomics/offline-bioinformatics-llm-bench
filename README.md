# offline-bioinformatics-llm-bench

Which open model should a bioinformatician keep on a laptop for when there is no wifi?

This scores local models in [LM Studio](https://lmstudio.ai) on questions with known answers, so the choice comes from a
number and can be repeated when new models come out.

- **Coding (10 tasks):** the model writes a bioinformatics function (variant normalization, UMI dedup, liftover...). It
  passes only if it matches `reference.py` on every hidden input.
- **General (12 questions):** probability, file formats, scheduling, a messy sample sheet. Each has one numeric answer.
  Whole numbers must match exactly, others within 1%.
- **Offline lookups (32 questions):** 24 facts about genes, formats and tools, plus 8 about things that don't exist, to
  see whether the model admits it doesn't know.

**Result, December 2026, on a 48 GB M4 Pro:** Muse-Glimmer-1.5-30B at *medium* effort got all 22 coding and general
questions right, three times each, in about two minutes per answer. At *low* effort it was a close second and more than
twice as fast. At its default effort it scored lower, mostly because it hit the 14-minute limit, and Qwen4-35B-A3B at
its own default would have won. Qwen4 was ahead on lookups. Full tables, bugs and caveats:
[docs/RESULTS.md](docs/RESULTS.md).

## Run

Needs a Mac (the grader uses the macOS sandbox), Python 3.12 or later, and LM Studio with its `lms` command.

```bash
lms get <Hugging Face URL> -y           # download a candidate
python3 bench.py <model> [<model> ...]  # names from `lms ls`
python3 lookup.py <model>               # the offline lookup test
```

It unloads whatever model is loaded, and it runs code written by the model: read [SECURITY.md](SECURITY.md) first.

Every reply is saved to `results/` as it arrives, so if a run stops, run the same command again and it picks up from
there. To start a model over, delete its file in `results/`. Don't open or quit the LM Studio app during a run, since that
can restart the engine. The answers behind the published tables are in `results/published/`, and runs never read them.

To compare with a hosted model, prefix its OpenRouter name, e.g. `openrouter/meta/muse-ember-1.1`, and set
`OPENROUTER_API_KEY`. That sends the questions to OpenRouter and costs a few cents.

## How the winner is chosen

Set before any model was scored. [What changed later](docs/RESULTS.md#what-to-be-careful-about) is listed with the
results.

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

If the hashes match, make a copy of the model with a different default level. On a Mac it takes almost no extra disk space:

```bash
python3 -m scripts.effort_copy ~/.lmstudio/models/<publisher>/<model folder> low
```

It works on the two models here. For others it may find no level to change, and in a GGUF file the new level can't be
longer than the old one. Either way it stops and removes the copy.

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
results/       your runs; published/ has every answer behind the tables
scripts/       effort_check, effort_copy, results_table, figure, explain_misses, check_key, firewall_scan
```

## Is the answer key right?

`scripts/check_key.py` compares three of the ten coding answers with outside tools: `bcftools norm`, R's `p.adjust`, and
a plain recursion for affine alignment. All 271 cases agree. A separate review, also by Claude, then checked all ten: five
more against pysam, `bcftools +fill-tags`, pyliftover, Biopython and UMI-tools, and `introns` and `genomic_to_cds` against
a base-by-base count. Nothing differed, but those checks are not in this repo. Lookup answers come from Ensembl, UniProt,
the SAM and VCF specifications and each tool's manual.

`tests/test_hidden_inputs.py` holds wrong solutions that an earlier version let through.

## Test

With [uv](https://docs.astral.sh/uv/):

```bash
uv sync && uv run pytest
```

[SECURITY.md](SECURITY.md) covers what the code runs, sends and never commits.

Built with [Claude Code](https://claude.com/claude-code). The answers are public now, so future models may have seen them.

## License

MIT.
