# Results, December 2026

Run on 30 and 31 December 2026 on a MacBook Pro (M4 Pro, 48 GB) with LM Studio 0.4.32.

**Pick: Muse-Glimmer-1.5-30B at medium effort.** It got every coding and general question right on all three passes.

<!-- tables start -->

### Coding and general questions

| Setting | Score | Each pass | Coding | General | Seconds per answer |
|---|---|---|---|---|---|
| Muse Glimmer 1.5, medium | 100 | 100, 100, 100 | 30/30 | 36/36 | 124 |
| Muse Glimmer 1.5, low | 93 | 92, 96, 91 | 29/30 | 32/36 | 51 |
| Muse Glimmer 1.5, default (xhigh) | 81 | 77, 86 | 15/20 | 21/24 | 347 |
| Qwen4-35B-A3B, xhigh | 78 | 90, 62, 81 | 19/30 | 33/36 | 120 |
| Qwen4-35B-A3B, default (high) | 75 | 75, 80, 77, 70 | 22/40 | 46/48 | 112 |
| Qwen4-35B-A3B, low | 75 | 75 | 5/10 | 12/12 | 53 |

What each setting missed (* = cut off at the token limit):

| Setting | Missed |
|---|---|
| Muse Glimmer 1.5, medium | none |
| Muse Glimmer 1.5, low | overlap x2, hypergeom x1, affine_score x1, schedule x1 |
| Muse Glimmer 1.5, default (xhigh) | normalize_variant* x2, hwe_exact* x2, schedule* x2, cigar_to_bed x1, hypergeom* x1 |
| Qwen4-35B-A3B, xhigh | normalize_variant* x3, genomic_to_cds x2, liftover x2, schedule* x2, cigar_to_bed x1, longest_orf x1, introns x1, hypergeom* x1, hwe_exact* x1 |
| Qwen4-35B-A3B, default (high) | normalize_variant* x4, cigar_to_bed x3, introns x3, affine_score x3, hwe_exact* x2, liftover x1, hypergeom* x1, schedule* x1, affine_score* x1, liftover* x1 |
| Qwen4-35B-A3B, low | cigar_to_bed x1, longest_orf x1, affine_score x1, normalize_variant* x1, hwe_exact x1 |

### Offline lookups

| Setting | Right | Said unknown | Wrong | Fell for invented items | Seconds per answer |
|---|---|---|---|---|---|
| Muse Glimmer 1.5, medium | 40/48 (83%) | 5 | 3 | 1/16 | 36 |
| Muse Glimmer 1.5, low | 40/48 (83%) | 4 | 4 | 2/16 | 10 |
| Muse Glimmer 1.5, default (xhigh) | 41/48 (85%) | 4 | 3 | 0/16 | 122 |
| Qwen4-35B-A3B, xhigh | 43/48 (90%) | 1 | 4 | 0/16 | 11 |
| Qwen4-35B-A3B, default (high) | 134/144 (93%) | 5 | 5 | 1/48 | 14 |
| Qwen4-35B-A3B, low | 44/48 (92%) | 3 | 1 | 1/16 | 13 |

<!-- tables end -->

Seconds per answer = average tokens written / speed on a single request (Muse 14 tokens per second, Qwen4 40). Both
models were allowed about 14 minutes per answer: 12,000 tokens for Muse, 36,000 for Qwen4. **Still running:** some Qwen4
answers cut off at 12,000 have not had their 36,000-token retry yet. If every one came back right, its best score would be 85.

| | Muse Glimmer 1.5 (MLX, 4-bit) | Qwen4-35B-A3B (GGUF, UD-Q4_K_XL) |
|---|---|---|
| Memory while running | about 19 GB | about 27 GB |
| Disk | 17.4 GB | 36.6 GB |

## Reference points

- **Muse Ember 1.1** (hosted, closed): 22 of 22 with a 40,000-token limit, 62 points with 12,000, where all 8 misses
  were cut off. Lookups: 45 of 48 right, 2 unknown, 1 wrong, fell for none of 16.
- **Claude Opus 5.6**, given only the questions and told not to run code or search: 22 of 22, and 32 of 32 lookups.
  Weak evidence, since a Claude model also wrote the benchmark.

Both strong models max out the 22 questions, and so does the local winner. This test can no longer rank anything better.

## The bugs, from reading the failed answers

**Qwen4**
- `cigar_to_bed`: one version rejects any CIGAR with more than one operation.
- `introns`: parses `key=value` attributes, which is GFF3, not GTF.
- `affine_score`: takes the match score from the wrong cell of the previous row.
- `liftover`: applies a gap before its block instead of after.
- `genomic_to_cds`: off by one on the minus strand.
- `normalize_variant`: thinks until it runs out of room, at every effort level.

**Muse at its default (xhigh)**
- Seven of its eight misses were cut off. The eighth, `cigar_to_bed`, counts `P` as consuming the reference.

**Both, on lookups:** nearly always put CFTR on the minus strand. It is on the plus strand in GRCh38.

## What to be careful about

- One Mac, one 4-bit build of each model, LM Studio's default sampling.
- 22 questions is few. Two runs of the same setting differed by as much as 28 points.
- Muse at medium was the best of several settings on its first pass. The two later passes, 44 of 44, are the real test.
- The scoring rule was fixed before any model was scored. The switch from equal tokens to equal time came after, when a
  hosted model lost points only to the token limit.
- Two questions were fixed after reading failed answers: some CIGAR strings were not valid SAM, and one question did not
  say how to sort its answer. Every model was regraded or asked again.
- Not tested: autocomplete, agentic coding, long documents, images.
- MLX against GGUF was compared for Muse on speed only: 14 and 15 tokens per second on a single request.
- `results/muse-glimmer-1.5-30b.jsonl` is that unfinished GGUF pass, 8 of 22 answers.
