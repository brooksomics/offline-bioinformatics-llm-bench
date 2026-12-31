"""The questions. Coding answers come from reference.py; QA answers are computed here."""

import random
from datetime import date, timedelta
from math import comb, exp

rng = random.Random(20261230)


def dna(n, letters="ACGT"):
    return "".join(rng.choices(letters, k=n))


def cigar():
    clips = [rng.choice(["", f"{rng.randint(1, 50)}{op}"]) for op in "HSSH"]
    middle = "".join(f"{rng.randint(1, 150)}{op}" for op in rng.sample("MIDNP=X", 5))
    return clips[0] + clips[1] + middle + clips[2] + clips[3]


def variant():
    ref = "N" + "".join(dna(rng.randint(1, 3)) * rng.randint(1, 5) for _ in range(6))
    pos = rng.randint(2, len(ref) - 4)
    old = ref[pos - 1 : pos - 1 + rng.randint(1, 4)]
    new = rng.choice([old[0], old + old, old[0] + dna(2), old + dna(1)])
    return [ref, pos, [old, new if new != old else old + old]]


def gtf():
    lines, attrs = ["#!genome-build x"], 'gene_name "HLA; transcript_id"; transcript_id "T{}"; exon_number "{}";'
    for t in range(3):
        at = rng.randint(1, 500)
        for e in range(rng.randint(1, 5)):
            end = at + rng.randint(0, 200)
            lines.append(f"chr1\tsrc\texon\t{at}\t{end}\t.\t{'+-'[t % 2]}\t.\t" + attrs.format(t, e))
            lines.append(f"chr1\tsrc\tCDS\t{at}\t{end}\t.\t{'+-'[t % 2]}\t0\t" + attrs.format(t, e))
            at = end + rng.choice([1, 2, 90])
    return [[lines[0], *rng.sample(lines[1:], len(lines) - 1)]]


def umis():
    seeds = [dna(5) for _ in range(3)]
    near = [s[:i] + rng.choice("ACGT") + s[i + 1 :] for s in seeds for i in range(5)]
    return [{u: rng.choice([1, 2, 3, 5, 9, 10, 19, 60]) for u in seeds + near + [dna(5)]}]


def chain():
    blocks = [[rng.randint(3, 30), rng.randint(0, 9), rng.randint(0, 9)] for _ in range(4)] + [[8, 0, 0]]
    body = {"t_start": 100, "q_start": 700, "q_size": 5000, "q_strand": rng.choice("+-"), "blocks": blocks}
    return [body, rng.randint(98, 190)]


def exons():
    starts = rng.sample(range(100, 1000, 60), 4)
    ex = [[s, s + rng.randint(5, 50)] for s in starts]
    s, e = rng.choice(ex)
    return [ex, rng.choice("+-"), rng.choice([s, e - 1, e, s - 1, (s + e) // 2])]


# Hand-written inputs for mistakes the random ones miss (tests/test_hidden_inputs.py)
EXTRA = {
    "cigar_to_bed": [[1, "10M5I10M"], [7, "3S4M2D4M100N4M"]],
    "normalize_variant": [["NACGT", 3, ["C", "G"]]],
    "bh_adjust": [[[]]],
    "longest_orf": [["ATGTGGTAACATGGCTTAA"], ["ATGGCTTAACATGTGGTAA"]],
    "introns": [
        [
            [
                'chr1\tsrc\ttranscript\t11\t400\t.\t+\t.\torig_transcript_id "A|1"; transcript_id "T9";',
                'chr1\tsrc\texon\t11\t100\t.\t+\t.\torig_transcript_id "A|1"; transcript_id "T9";',
                'chr1\tsrc\texon\t301\t400\t.\t+\t.\torig_transcript_id "A|1"; transcript_id "T9";',
                'chr1\tsrc\tCDS\t51\t100\t.\t+\t0\torig_transcript_id "A|1"; transcript_id "T9";',
                'chr1\tsrc\tCDS\t301\t350\t.\t+\t2\torig_transcript_id "A|1"; transcript_id "T9";',
                'chr1\tsrc\ttranscript\t501\t900\t.\t-\t.\ttranscript_id "T8";',
                'chr1\tsrc\texon\t501\t600\t.\t-\t.\ttranscript_id "T8";',
                'chr1\tsrc\texon\t801\t900\t.\t-\t.\ttranscript_id "T8";',
                'chr1\tsrc\tstop_codon\t351\t353\t.\t+\t0\ttranscript_id "T9";',
            ]
        ]
    ],
    "dedup_umis": [[{"TTTTT": 1, "TTTTA": 1}], [{"AAAAA": 1, "AAAAT": 1, "CCCCC": 4}]],
}


def code(name, spec, cases):
    prompt = (
        f"Write a Python function for this bioinformatics task.\n\n{spec}\n\nUse only the standard "
        "library. Reply with one ```python code block containing the complete function."
    )
    return {"id": name, "kind": "code", "prompt": prompt, "cases": cases + EXTRA.get(name, [])}


def qa(name, question, answer):
    prompt = f"{question}\n\nWork it out, then end with one line in exactly this form:\nANSWER: <number>"
    return {"id": name, "kind": "qa", "prompt": prompt, "answer": answer, "tol": 0 if isinstance(answer, int) else 0.01}


CODE = [
    code(
        "cigar_to_bed",
        "cigar_to_bed(pos, cigar): given a SAM POS (1-based) and CIGAR string, return the "
        "reference interval covered as a 0-based half-open tuple (start, end). Return None if cigar is '*'.",
        [[rng.randint(1, 10**6), cigar()] for _ in range(30)] + [[5, "*"]],
    ),
    code(
        "normalize_variant",
        "normalize_variant(ref_seq, pos, alleles): normalize a VCF variant (left-align and "
        "make parsimonious, as `vt normalize` or `bcftools norm` do). ref_seq is the chromosome sequence, pos the "
        "1-based position, alleles a list [REF, ALT] of differing non-empty strings. Return (pos, ref, alt), with "
        "neither allele empty. Variants never need to shift past position 1.",
        [variant() for _ in range(150)],
    ),
    code(
        "bh_adjust",
        "bh_adjust(pvalues): return Benjamini-Hochberg adjusted p-values as a list in the input "
        "order, equal to R's p.adjust(p, method='BH'). An empty list returns an empty list.",
        [[[round(rng.random() ** 3, 3) for _ in range(rng.randint(0, 15))]] for _ in range(40)],
    ),
    code(
        "longest_orf",
        "longest_orf(seq): seq contains only A, C, G, T. Search all six reading frames for ORFs "
        "that start with ATG and end at the first in-frame stop codon (an ORF with no stop does not count). "
        "Return the longest protein in one-letter codes without the stop. Break length ties by returning the "
        "alphabetically first protein. Return '' if there is none. Use the standard genetic code.",
        [[dna(rng.choice([12, 60, 150, 400]))] for _ in range(60)],
    ),
    code(
        "introns",
        "introns(gtf_lines): gtf_lines is a list of GTF lines (tab-separated, no newline), possibly "
        "with '#' comment lines, other feature types, exons in any order, and attribute values containing "
        "semicolons or key names inside the quotes. Return a dict mapping every transcript_id that has exon "
        "features to its introns: a list of 0-based half-open (start, end) tuples in ascending genomic order. "
        "Exons that touch with no gap have no intron between them. Single-exon transcripts map to [].",
        [gtf() for _ in range(30)],
    ),
    code(
        "affine_score",
        "affine_score(a, b, params): return the optimal GLOBAL alignment score of strings a and b "
        "(either may be empty) with affine gaps. params is [match, mismatch, gap_open, gap_extend]; the scores "
        "are added, so penalties are negative. A gap of length k scores gap_open + k * gap_extend. End gaps are "
        "scored like any other. An insertion may directly follow a deletion or the reverse; each is its own gap.",
        [
            [
                dna(rng.randint(0, 14), "ACG"),
                dna(rng.randint(0, 14), "ACG"),
                rng.choice([[1, -1, -2, -1], [2, -3, -5, -2], [1, -9, -1, -1], [5, -4, -10, 0]]),
            ]
            for _ in range(80)
        ],
    ),
    code(
        "dedup_umis",
        "dedup_umis(counts): counts maps equal-length UMI strings to read counts. Collapse them with "
        "the UMI-tools directional method: UMI a connects to UMI b if their Hamming distance is exactly 1 and "
        "count(a) >= 2 * count(b) - 1. Take UMIs in order of descending count (ties alphabetical); each one not "
        "yet assigned founds a group and absorbs every unassigned UMI reachable from it through directed "
        "connections. Return the list of founding UMIs in alphabetical order.",
        [umis() for _ in range(60)],
    ),
    code(
        "hwe_exact",
        "hwe_exact(hets, hom_a, hom_b): return the two-sided exact test p-value for Hardy-Weinberg "
        "equilibrium (Wigginton et al. 2005, no mid-p): conditional on the allele counts, sum the probabilities "
        "of all heterozygote counts that are no more likely than the observed one. Total samples is at least 1.",
        [[rng.randint(0, 60), rng.randint(0, 60), rng.randint(1, 25)] for _ in range(40)],
    ),
    code(
        "genomic_to_cds",
        "genomic_to_cds(exons, strand, pos): exons is an unsorted list of non-overlapping "
        "0-based half-open [start, end] coding intervals, strand is '+' or '-', pos is a 0-based genomic "
        "position. Return the 1-based coding (c.) position in transcript orientation, or None if pos is not in "
        "an exon.",
        [exons() for _ in range(80)],
    ),
    code(
        "liftover",
        "liftover(chain, pos): map a 0-based target position to the query using one UCSC chain. chain "
        "is a dict with t_start, q_start, q_size, q_strand and blocks, a list of [size, dt, dq] (aligned block "
        "size, then the gaps before the next block in target and query). The target strand is always '+'. When "
        "q_strand is '-', q_start and the block coordinates are on the reverse-complemented query, as in the "
        "chain format. Return the 0-based position on the query's FORWARD strand, or None if pos is in a gap or "
        "outside the chain.",
        [chain() for _ in range(80)],
    ),
]

RUNS = [
    ("S01", "tumor", "41.2M", 41.2, "2026-03-02", "PASS"),
    ("S02", "normal", "38,500,000", 38.5, "2026-03-02", "PASS"),
    ("S03", "Tumour", "9.8M", 9.8, "2026-03-02", "FAIL"),
    ("S03", "tumor", "52,100,000", 52.1, "2026-03-19", "PASS"),
    ("S04", "tumor", "47.7M", 47.7, "2026-03-05", "PASS"),
    ("S04", "tumor", "12.4M", 12.4, "2026-04-01", "PASS"),
    ("S05", "TUMOR", "60,250,000", 60.25, "2026-03-07", "pass"),
    ("S05", "tumor", "33.0M", 33.0, "2026-03-28", "FAIL"),
    ("S06", "normal", "44.9M", 44.9, "2026-03-09", "PASS"),
    ("S07", "tumor", "29,750,000", 29.75, "2026-03-11", "PASS"),
]
SHEET = "\n".join(f"{s} | {t} | {reads} | {day} | {qc}" for s, t, reads, _, day, qc in RUNS)
LATEST = {r[0]: r for r in sorted(RUNS, key=lambda r: r[4])}
SHEET_ANSWER = sum(r[3] for r in LATEST.values() if r[1].lower() != "normal" and r[5] == "PASS")
DAYS = [date(2026, 2, 17) + timedelta(d) for d in range((date(2027, 11, 5) - date(2026, 2, 17)).days + 1)]

QA = [
    qa(
        "samtools_filter",
        "What single integer do you pass to `samtools view -F` to drop reads that are unmapped, "
        "secondary, QC-failed, duplicate or supplementary, and no others?",
        4 + 256 + 512 + 1024 + 2048,
    ),
    qa(
        "uncovered_bases",
        "A 5,000,000 bp genome is sequenced with 166,666.67 random reads of 150 bp (5x). Under the "
        "Lander-Waterman/Poisson model, how many bases are expected to have zero coverage?",
        5e6 * exp(-5),
    ),
    qa(
        "ppv",
        "A disease affects 1 in 1,000 people. A test has 99% sensitivity and 99.5% specificity. What is the "
        "probability (0-1) that a random person who tests positive has it?",
        0.00099 / (0.00099 + 0.999 * 0.005),
    ),
    qa(
        "tpm",
        "Only three genes are expressed. A: 100 reads, 1 kb. B: 300 reads, 2 kb. C: 600 reads, 6 kb. What is "
        "the TPM of gene B?",
        150 / 350 * 1e6,
    ),
    qa(
        "overlap",
        "A BED line reads `chr1 100 200`. A GTF feature on chr1 has start 200 and end 300. How many bases "
        "do they share?",
        1,
    ),
    qa(
        "carrier_risk",
        "A healthy woman's brother has cystic fibrosis (autosomal recessive); their parents are "
        "healthy. Her partner is unrelated, with a 1 in 25 chance of being a carrier. What is the probability (0-1) "
        "that their first child is affected?",
        2 / 3 / 25 / 4,
    ),
    qa("read_length", "A SAM record has CIGAR 5S10M2I3D20M100N5M3H. How long is its SEQ field?", 42),
    qa(
        "error_free",
        "A read has 100 bases at Phred Q20 and 50 bases at Q30. Assuming independent errors, what is "
        "the probability (0-1) that it has no errors?",
        0.99**100 * 0.999**50,
    ),
    qa(
        "hypergeom",
        "Of 1,000 genes tested, 50 are in a pathway and 20 are differentially expressed. If the 20 were "
        "drawn at random, what is the probability (0-1) that 3 or more are in the pathway?",
        1 - sum(comb(50, k) * comb(950, 20 - k) for k in range(3)) / comb(1000, 20),
    ),
    qa(
        "schedule",
        "Six jobs run on 2 identical machines, one job per machine at a time, without interruption. Hours: "
        "A 2, B 3, C 4, D 2, E 6, F 1. B and C need A finished; D needs B and C; F needs D and E. What is the "
        "shortest possible total time in hours?",
        12,
    ),
    qa(
        "sample_sheet",
        f"Sequencing runs, as sample | type | reads | date | QC:\n\n{SHEET}\n\nSome samples were run "
        "more than once; only the most recent run of each sample counts. How many million reads in total come from "
        "tumor samples whose counted run passed QC?",
        SHEET_ANSWER,
    ),
    qa(
        "weekdays",
        "How many weekdays (Monday to Friday) are there from 17 February 2026 to 5 November 2027, counting "
        "both end dates? Ignore holidays.",
        sum(d.weekday() < 5 for d in DAYS),
    ),
]
