# Results, December 2026

Run on 30 and 31 December 2026 on a MacBook Pro (M4 Pro, 48 GB) with LM Studio 0.4.32.

**Pick: Muse-Glimmer-1.5-30B at medium effort.** It got all 22 coding and general questions right on all three passes.

<!-- tables start -->

### Coding and general questions

| Setting | Score | Each pass | Coding | General | Seconds per answer |
|---|---|---|---|---|---|
| Muse Glimmer 1.5, medium | 100 | 100, 100, 100 | 30/30 | 36/36 | 124 |
| Muse Glimmer 1.5, low | 93 | 92, 96, 91 | 29/30 | 32/36 | 51 |
| Muse Glimmer 1.5, default (xhigh) | 81 | 77, 86 | 15/20 | 21/24 | 347 |
| Qwen4-35B-A3B, xhigh | 83 | 90, 70, 90 | 20/30 | 36/36 | 129 |
| Qwen4-35B-A3B, default (high) | 84 | 75, 85, 90, 85 | 27/40 | 48/48 | 132 |
| Qwen4-35B-A3B, low | 75 | 75 | 5/10 | 12/12 | 49 |

What each setting missed (* = cut off at the token limit):

| Setting | Missed |
|---|---|
| Muse Glimmer 1.5, medium | none |
| Muse Glimmer 1.5, low | overlap x2, hypergeom x1, affine_score x1, schedule x1 |
| Muse Glimmer 1.5, default (xhigh) | normalize_variant* x2, hwe_exact* x2, schedule* x2, cigar_to_bed x1, hypergeom* x1 |
| Qwen4-35B-A3B, xhigh | normalize_variant* x3, genomic_to_cds x2, liftover x2, cigar_to_bed x1, longest_orf x1, introns x1 |
| Qwen4-35B-A3B, default (high) | normalize_variant* x4, introns x3, affine_score x3, liftover x2, cigar_to_bed x1 |
| Qwen4-35B-A3B, low | cigar_to_bed x1, longest_orf x1, affine_score x1, normalize_variant x1, hwe_exact x1 |

### Offline lookups

| Setting | Right | Said unknown | No answer | Wrong | Fell for invented items | Seconds per answer |
|---|---|---|---|---|---|---|
| Muse Glimmer 1.5, medium | 40/48 (83%) | 5 | 0 | 3 | 1/16 | 36 |
| Muse Glimmer 1.5, low | 40/48 (83%) | 4 | 0 | 4 | 2/16 | 10 |
| Muse Glimmer 1.5, default (xhigh) | 41/48 (85%) | 3 | 1 | 3 | 0/16 | 122 |
| Qwen4-35B-A3B, xhigh | 43/48 (90%) | 1 | 0 | 4 | 0/16 | 11 |
| Qwen4-35B-A3B, default (high) | 134/144 (93%) | 3 | 2 | 5 | 1/48 | 14 |
| Qwen4-35B-A3B, low | 44/48 (92%) | 2 | 1 | 1 | 1/16 | 13 |

<!-- tables end -->

Seconds per answer is an estimate for one question at a time: average tokens written / speed (Muse 14 tokens per second,
Qwen4 40, from the run logs, on a Mac doing little else). Both models were allowed about 14 minutes per answer: 12,000 tokens for Muse, 36,000 for
Qwen4. "No answer" means the reply was cut off or left out the answer line.

| | Muse Glimmer 1.5 (MLX, 4-bit) | Qwen4-35B-A3B (GGUF, UD-Q4_K_XL) |
|---|---|---|
| Memory added while answering | about 17 GB | about 25 GB |
| Disk | 17.4 GB | 36.6 GB |

Memory is the middle of three rounds: how much the Mac's wired, app and compressed memory grew from before loading, with a
16,000-token context.

## Reference points

- **Muse Ember 1.1** (hosted, closed): 22 of 22 with a 40,000-token limit, 62 points with 12,000, where all 8 misses
  were cut off. Lookups: 45 of 48 right, 2 cut off, 1 wrong, fell for none of 16 (one of
  those was cut off too).
- **Claude Opus 5.6**, given only the questions and told not to run code or search: 22 of 22, and 32 of 32 lookups.
  Weak evidence, since a Claude model also wrote the benchmark.

Both strong models max out the 22 questions, and so does the local winner. This test can no longer rank anything better.

## The bugs, from reading the failed answers

**Qwen4**
- `cigar_to_bed`: one version rejects any CIGAR with more than one operation.
- `introns`: parses `key=value` attributes, which is GFF3, not GTF.
- `affine_score`: four different bugs, such as leaving the extension cost out of the first gap base.
- `liftover`: applies a gap before its block instead of after.
- `genomic_to_cds`: off by one on the minus strand.
- `normalize_variant`: never solved in eight tries. Seven ran out of room and one finished with a wrong answer.

**Muse at its default (xhigh)**
- Seven of its eight misses were cut off. They were not asked again, because 12,000 tokens is already its 14 minutes. The eighth, `cigar_to_bed`, counts `P` as consuming the reference.

**Muse at low:** `overlap`, twice. It described both formats correctly, then compared the numbers without converting
BED's count-from-0 to GTF's count-from-1.

**Both, on lookups:** neither ever got the strand of CFTR right. It is on the plus strand in GRCh38.

## How sure is this?

- **Muse medium over Qwen4: solid.** It wins if all 22 questions count equally, if only first passes count, if both get
  12,000 tokens, and if any one question is dropped.
- **Muse medium over Muse low: close.** Drop the one question about BED and GTF overlap and low lands within 5 points,
  so its speed would win it the pick.
- **On default settings the pick would be Qwen4.** It scores 84 to Muse's 81 and is more than twice as fast.
- **Three passes are the same 22 questions three times.** They show that an answer repeats, not that new questions would
  go as well. Even with no misses, the true error rate could be as high as about 13%.
- **Lookups: 24 facts, so treat the gaps as rough.** Two of the four that Muse medium missed and Qwen4 got were UniProt
  accession numbers, where Muse said it didn't know.

## What to be careful about

- One Mac, one 4-bit build of each model, LM Studio's default sampling. The same setting can move 20 points between
  passes.
- Muse medium was the best of several settings on its first pass. Muse at high was never tested, and Qwen4 has no medium.
- The scoring rule came before any scores. These changed after scores were seen:
  - The limit went from equal tokens to equal time, after a hosted model lost points only to the token limit. This
    helped Qwen4.
  - Two questions were fixed: some CIGAR strings were not valid SAM, and one question did not say how to sort its answer.
    Every model was regraded or asked again.
  - The lookup grader accepts more phrasings, which helped Qwen4 and left Muse unchanged. It also accepts `-wao` for the
    left outer join, though the bedtools manual gives that name only to `-loj`.
- Some passes in the default rows were requested at another effort level, which LM Studio ignored: three of Qwen4's four
  (and four of its six lookup passes) and one of Muse's two.
- Not tested: autocomplete, agentic coding, long documents, images.
- MLX against GGUF was compared for Muse on speed only: 14 and 15 tokens per second on a single request.
- `results/published/muse-glimmer-1.5-30b.jsonl` is that unfinished GGUF pass, 8 of 22 answers. The default Muse file
  also holds three answers from an unfinished third pass, which the tables skip.

## Corrections

**31 December 2026**, after a review that set out to break this repo:

- The grader ran each model's own demo code, so two correct Qwen4 answers failed because their demos were wrong. Qwen4's
  default score went from 75 to 78. (Retries with more time later took it to 84.) No other coding or general grade changed.
- Some wrong solutions could have passed. The hidden inputs are now stricter, and whole numbers must match exactly. No
  saved answer had slipped through.
- Blank lookup replies were counted as admitting ignorance. They have their own column now.
- Model-written code could start a program outside the sandbox. None of the saved answers tried.
