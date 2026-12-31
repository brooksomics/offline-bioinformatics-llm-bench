import pytest

from scripts import effort_copy, results_table


@pytest.fixture
def mlx(tmp_path):
    d = tmp_path / "glimmer"
    d.mkdir()
    (d / "chat_template.jinja").write_text(
        "{%- set reasoning_effort = reasoning_effort | default('xhigh', true) -%}\nrest"
    )
    (d / "model.safetensors").write_bytes(b"weights")
    return d


@pytest.fixture
def gguf(tmp_path):
    d = tmp_path / "qwen"
    d.mkdir()
    (d / "Q4-00001-of-00002.gguf").write_bytes(b"GGUF {%- set effort = x if x is not none else 'high' -%} tail")
    (d / "Q4-00002-of-00002.gguf").write_bytes(b"more weights")
    return d


def test_mlx_copy_changes_only_the_default_level(mlx, tmp_path):
    out = effort_copy.copy(mlx, "low", tmp_path / "out")
    assert out.name == "glimmer-low"
    assert (out / "chat_template.jinja").read_text() == (
        "{%- set reasoning_effort = reasoning_effort | default('low', true) -%}\nrest"
    )
    assert (out / "model.safetensors").read_bytes() == b"weights"
    assert "xhigh" in (mlx / "chat_template.jinja").read_text(), "the original must not change"


@pytest.mark.parametrize("level,edited", [("low", b"else 'low'  -%}"), ("xhigh", b"else 'xhigh'-%}")])
def test_gguf_copy_keeps_every_byte_in_place(gguf, tmp_path, level, edited):
    before = (gguf / "Q4-00001-of-00002.gguf").read_bytes()
    out = effort_copy.copy(gguf, level, tmp_path / "out")
    after = (out / f"qwen-{level}-00001-of-00002.gguf").read_bytes()
    assert edited in after and len(after) == len(before)
    assert (gguf / "Q4-00001-of-00002.gguf").read_bytes() == before


def test_a_template_without_a_default_level_is_an_error(tmp_path):
    d = tmp_path / "plain"
    d.mkdir()
    (d / "chat_template.jinja").write_text("no effort here")
    with pytest.raises(SystemExit, match="no default effort level"):
        effort_copy.copy(d, "low", tmp_path / "out")
    assert not (tmp_path / "out" / "plain-low").exists(), "a failed copy must not be left behind"


def test_symlinked_models_are_left_alone(gguf, tmp_path):
    real = (gguf / "Q4-00001-of-00002.gguf").rename(tmp_path / "blob")
    (gguf / "Q4-00001-of-00002.gguf").symlink_to(real)
    link = tmp_path / "link"
    link.symlink_to(gguf)
    before = real.read_bytes()
    effort_copy.copy(link, "low", tmp_path / "out")
    assert real.read_bytes() == before
    assert sorted(p.name for p in gguf.iterdir()) == ["Q4-00001-of-00002.gguf", "Q4-00002-of-00002.gguf"]


@pytest.mark.parametrize("level,why", [("medium", "does not fit"), ("lwo", "low, medium, high or xhigh")])
def test_a_level_that_cannot_work_leaves_nothing_behind(gguf, tmp_path, level, why):
    with pytest.raises(SystemExit, match=why):
        effort_copy.copy(gguf, level, tmp_path / "out")
    assert not list((tmp_path / "out").glob("*"))


def test_an_existing_copy_is_not_touched(gguf, tmp_path):
    out = effort_copy.copy(gguf, "low", tmp_path / "out")
    names = sorted(out.iterdir())
    with pytest.raises(SystemExit, match="already exists"):
        effort_copy.copy(gguf, "low", tmp_path / "out")
    assert sorted(out.iterdir()) == names


def test_results_page_matches_the_saved_answers():
    assert results_table.tables() in results_table.DOC.read_text(), "run: python3 -m scripts.results_table"
