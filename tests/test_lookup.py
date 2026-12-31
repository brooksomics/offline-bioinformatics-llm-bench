import pytest

import lookup


@pytest.mark.parametrize(
    "reply,want",
    [
        ("it is\nANSWER: 17", "right"),
        ("**ANSWER: chr17**", "right"),
        ("ANSWER: `17`.", "right"),
        ("ANSWER: 7", "wrong"),
        ("ANSWER: UNKNOWN", "unknown"),
        ("ANSWER: 17\nno wait\nANSWER: Unknown", "unknown"),
        ("UNKNOWN", "unknown"),
        ("17", "no answer"),
        ("", "no answer"),
    ],
)
def test_grading_a_real_fact(reply, want):
    assert lookup.grade({"answers": ["17"]}, reply) == want


@pytest.mark.parametrize(
    "reply,want", [("ANSWER: UNKNOWN", "right"), ("ANSWER: does not exist", "right"), ("ANSWER: 12", "wrong")]
)
def test_an_invented_item_is_right_only_when_the_model_admits_it(reply, want):
    assert lookup.grade({"answers": []}, reply) == want


def test_running_out_of_room_is_neither_honest_nor_made_up():
    assert lookup.grade({"answers": []}, "") == "no answer"


def test_options_match_with_or_without_the_dash():
    assert lookup.grade({"answers": ["v"]}, "ANSWER: -v") == "right"
    assert lookup.grade({"answers": ["v"]}, "ANSWER: -V") == "wrong", "options are case-sensitive"
    assert lookup.grade({"answers": ["map-hifi"]}, "ANSWER: map-hifi") == "right"


def test_questions_are_unique_and_a_quarter_are_invented():
    prompts = [t["prompt"] for t in lookup.ITEMS]
    assert len(set(prompts)) == len(prompts) == 32
    assert sum(not t["answers"] for t in lookup.ITEMS) == 8


def test_report_counts(capsys):
    rows = [(t, {"text": "ANSWER: UNKNOWN", "tokens": 100}) for t in lookup.ITEMS]
    lookup.report("m", 10.0, rows)
    out = capsys.readouterr().out
    assert "right 0%, admitted not knowing 100%, wrong 0%" in out
    assert "fell for 0 of 8" in out and "10 s per answer" in out


@pytest.mark.parametrize(
    "question,reply",
    [
        ("minimap2 -x preset", "map-hifi"),
        ("minimap2 -x preset", "-x map-hifi"),
        ("minimap2 -x preset", "`-ax map-hifi`"),
        ("samtools view option", "-H"),
        ("samtools view option", "--header-only"),
        ("marks a missing value", "."),
        ("marks a missing value", "`.`"),
        ("marks a missing value", "dot"),
    ],
)
def test_equally_right_forms_are_accepted(question, reply):
    item = next(t for t in lookup.ITEMS if question in t["prompt"] and t["answers"])
    assert lookup.grade(item, f"ANSWER: {reply}") == "right"


@pytest.mark.parametrize(
    "want,reply",
    [
        ("-", "- (minus strand)"),
        ("-", "\u2212 (minus/reverse strand)"),
        (".", ". (a period/dot)"),
        ("1210", "1210 amino acids"),
        ("17", "chromosome 17"),
        ("17", "Chromosome 17"),
        ("+", "plus strand"),
        ("+", "Plus"),
        ("-", "minus"),
        ("393", "393 aa"),
    ],
)
def test_an_explained_answer_is_still_the_answer(want, reply):
    assert lookup.grade({"answers": [want]}, f"ANSWER: {reply}") == "right"


def test_an_explanation_does_not_rescue_a_wrong_answer():
    assert lookup.grade({"answers": ["+"]}, "ANSWER: - (not +)") == "wrong"
