"""Hand-derived values: if these fail, the benchmark's own answer key is wrong."""

import itertools
import json
import re

import pytest

import reference as r
from grading import same
from tasks import CODE, QA

GTF = [
    "#!comment",
    'chr1\tx\texon\t301\t400\t.\t-\t.\tgene_name "a;b"; transcript_id "T1";',
    'chr1\tx\texon\t101\t200\t.\t-\t.\ttranscript_id "T1";',
    'chr1\tx\tCDS\t101\t150\t.\t-\t.\ttranscript_id "T1";',
    'chr1\tx\texon\t1\t9\t.\t+\t.\ttranscript_id "T2";',
]
PLUS = {"t_start": 100, "q_start": 1000, "q_size": 5000, "q_strand": "+", "blocks": [[10, 5, 0], [20, 0, 3], [5, 0, 0]]}
MINUS = PLUS | {"q_strand": "-"}
EXONS = [[100, 110], [200, 210]]
REPEAT = "GGGCACACACAGGG"

CASES = [
    (r.cigar_to_bed, (100, "5S10M2I3D20M100N5M3H"), (99, 237)),
    (r.cigar_to_bed, (100, "*"), None),
    (r.normalize_variant, (REPEAT, 7, ["ACA", "A"]), (3, "GCA", "G")),
    (r.normalize_variant, (REPEAT, 3, ["GCA", "GCT"]), (5, "A", "T")),
    (r.bh_adjust, ([0.01, 0.04, 0.03, 0.005],), [0.02, 0.04, 0.04, 0.02]),
    (r.longest_orf, ("CCATGAAATAGG",), "MK"),
    (r.longest_orf, ("TTAGGGTTTCAT",), "MKP"),
    (r.longest_orf, ("ATGAAACCC",), ""),
    (r.introns, (GTF,), {"T1": [(200, 300)], "T2": []}),
    (r.affine_score, ("ACGT", "AT", [1, -1, -2, -1]), -2),
    (r.affine_score, ("", "AAA", [1, -1, -2, -1]), -5),
    (r.dedup_umis, ({"ACGT": 100, "ACGA": 10, "ACTA": 4, "TTTT": 5},), ["ACGT", "TTTT"]),
    (r.dedup_umis, ({"AAAA": 10, "AAAT": 9},), ["AAAA", "AAAT"]),
    (r.hwe_exact, (0, 1, 1), 1 / 3),
    (r.hwe_exact, (2, 0, 0), 1.0),
    (r.genomic_to_cds, (EXONS, "+", 205), 16),
    (r.genomic_to_cds, (EXONS, "-", 205), 5),
    (r.genomic_to_cds, (EXONS, "-", 105), 15),
    (r.genomic_to_cds, (EXONS, "+", 110), None),
    (r.liftover, (PLUS, 105), 1005),
    (r.liftover, (PLUS, 112), None),
    (r.liftover, (PLUS, 115), 1010),
    (r.liftover, (PLUS, 135), 1033),
    (r.liftover, (MINUS, 105), 3994),
]


@pytest.mark.parametrize("fn,args,want", CASES)
def test_reference(fn, args, want):
    assert same(json.loads(json.dumps(fn(*args))), json.loads(json.dumps(want)))


def test_every_code_task_has_a_reference_and_enough_cases():
    assert len(CODE) == 10
    for t in CODE:
        assert callable(getattr(r, t["id"])) and t["id"] in t["prompt"]
        assert len(t["cases"]) >= 20
        answers = {repr(getattr(r, t["id"])(*c)) for c in t["cases"]}
        assert len(answers) >= 5, f"{t['id']}: a constant answer could pass"


HAND = {
    "samtools_filter": 3844,
    "uncovered_bases": 33690,
    "ppv": 0.1654,
    "tpm": 428571,
    "overlap": 1,
    "carrier_risk": 1 / 150,
    "read_length": 42,
    "error_free": 0.348,
}


@pytest.mark.parametrize("task_id,want", HAND.items())
def test_qa_answers_by_hand(task_id, want):
    got = next(t["answer"] for t in QA if t["id"] == task_id)
    assert got == pytest.approx(want, rel=0.002)


def _makespan(order, jobs, workers=2):
    end, free = {}, [0] * workers
    for name in order:
        length, deps = jobs[name]
        if any(d not in end for d in deps):
            return 10**9
        i = free.index(min(free))
        start = max([free[i], *(end[d] for d in deps)])
        end[name] = free[i] = start + length
    return max(end.values())


def test_schedule_answer_by_brute_force():
    task = next(t for t in QA if t["id"] == "schedule")
    jobs = {"A": (2, ""), "B": (3, "A"), "C": (4, "A"), "D": (2, "BC"), "E": (6, ""), "F": (1, "DE")}
    assert task["answer"] == min(_makespan(o, jobs) for o in itertools.permutations(jobs))


def test_cigar_cases_are_valid_sam():
    """A strict solution may reject bad CIGARs, so clips must only be at the ends."""
    cases = next(t["cases"] for t in CODE if t["id"] == "cigar_to_bed")
    for _, cigar in cases:
        assert cigar == "*" or re.fullmatch(r"(\d+H)?(\d+S)?(\d+[MIDNP=X])+(\d+S)?(\d+H)?", cigar), cigar
