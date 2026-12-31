"""Each wrong solution here once passed. The hidden inputs must catch it."""

import re
from collections import Counter

import pytest

import grading
import reference
from tasks import CODE, QA

FLIP = str.maketrans("ACGT", "TGCA")


def introns_reading(feature):
    def solve(lines):
        rows = [line.split("\t") for line in lines if not line.startswith("#")]
        kept = [[*r[:2], "exon", *r[3:]] for r in rows if feature in ("any", r[2])]
        return reference.introns(["\t".join(r) for r in kept])

    return solve


def introns_loose_key(lines):
    return reference.introns([re.sub(r'orig_(transcript_id "[^"]*")', r"\1", line) for line in lines])


def umis_ties_reversed(counts):
    return sorted(u.translate(FLIP) for u in reference.dedup_umis({k.translate(FLIP): n for k, n in counts.items()}))


def cigar_last_of_each(pos, cigar):
    last = {op: n for n, op in re.findall(r"(\d+)(\D)", cigar)}
    return reference.cigar_to_bed(pos, "".join(n + op for op, n in last.items()) or "*")


def variant_not_snv(ref_seq, pos, alleles):
    return reference.normalize_variant(ref_seq, pos, alleles) if len("".join(alleles)) > 2 else None


def orf_first_found(seq):
    # Reverse-complementing swaps the strands, so the first ORF found in a tie changes.
    best = reference.longest_orf(seq)
    hits = [m.start() for s in (seq, seq[::-1].translate(FLIP)) for m in re.finditer("ATG", s)]
    tied = {reference.longest_orf(s[i:]) for s in (seq, seq[::-1].translate(FLIP)) for i in range(len(s))}
    return max((p for p in tied if len(p) == len(best)), default="") if hits else ""


def hwe_rounded(hets, hom_a, hom_b):
    p = reference.hwe_exact(hets, hom_a, hom_b)
    return p if p > 1e-9 else 0.0


def bh_not_empty(pvalues):
    return reference.bh_adjust(pvalues) if pvalues else None


@pytest.mark.parametrize(
    "name,wrong",
    [
        ("introns", introns_reading("any")),
        ("introns", introns_reading("CDS")),
        ("introns", introns_loose_key),
        ("dedup_umis", umis_ties_reversed),
        ("cigar_to_bed", cigar_last_of_each),
        ("normalize_variant", variant_not_snv),
        ("longest_orf", orf_first_found),
        ("hwe_exact", hwe_rounded),
        ("bh_adjust", bh_not_empty),
    ],
)
def test_a_wrong_solution_is_caught(name, wrong):
    cases = next(t["cases"] for t in CODE if t["id"] == name)
    want = [getattr(reference, name)(*c) for c in cases]
    assert not all(grading.same(wrong(*c), w) for c, w in zip(cases, want, strict=True))


@pytest.mark.parametrize("name,close", [("samtools_filter", 3840), ("weekdays", 448), ("schedule", 12.1)])
def test_whole_number_answers_must_be_exact(name, close):
    task = next(t for t in QA if t["id"] == name)
    assert grading.grade(task, f"ANSWER: {task['answer']}")
    assert not grading.grade(task, f"ANSWER: {close}")


def test_question_ids_are_unique():
    assert max(Counter(t["id"] for t in CODE + QA).values()) == 1
