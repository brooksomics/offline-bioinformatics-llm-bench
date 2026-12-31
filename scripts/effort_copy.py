"""Copy a model folder with a different default reasoning effort, for when LM Studio ignores the setting.

Usage: python3 -m scripts.effort_copy <model folder> <level>
On APFS the copy shares the original's disk space. Restart nothing: LM Studio lists it as a new model.
"""

import mmap
import re
import shutil
import subprocess
import sys
from pathlib import Path

DEST = Path.home() / ".lmstudio" / "models" / "effort"
LEVELS = ("low", "medium", "high", "xhigh")
HEADER = 50_000_000  # bytes; a GGUF keeps its chat template in the metadata at the front


def edit_mlx(folder, level):
    path = folder / "chat_template.jinja"
    if not path.exists():
        return 0
    text, n = re.subn(r"(reasoning_effort \| default\(')\w+(', true\))", rf"\g<1>{level}\g<2>", path.read_text())
    path.write_text(text)
    return n


def edit_gguf(path, level):
    """Same-length edit, so nothing else in the file moves."""
    with path.open("r+b") as f, mmap.mmap(f.fileno(), 0) as m:
        found = list(re.finditer(rb"else '(?:low|medium|high|xhigh)' *-%}", m[:HEADER]))
        for hit in found:
            new = f"else '{level}'".encode().ljust(len(hit[0]) - 3) + b"-%}"
            if len(new) != len(hit[0]):
                sys.exit(f"'{level}' does not fit where this file says {hit[0].decode()}")
            m[hit.start() : hit.end()] = new
    return len(found)


def set_level(out, level):
    for path in out.glob("*.gguf"):  # LM Studio names GGUF models after the file
        shard = re.search(r"(-\d{5}-of-\d{5})?\.gguf$", path.name)[0]
        path.rename(out / f"{out.name}{shard}")
    if not edit_mlx(out, level) + sum(edit_gguf(p, level) for p in out.glob("*.gguf")):
        sys.exit(f"no default effort level found in {out.name}")


def copy(source, level, dest=DEST):
    if level not in LEVELS:
        sys.exit("the level must be low, medium, high or xhigh")
    out = Path(dest) / f"{Path(source).name}-{level}"
    if out.exists():
        sys.exit(f"{out} already exists")
    out.parent.mkdir(parents=True, exist_ok=True)
    try:
        # -L copies what a link points to, so an edit can never reach the original
        subprocess.run(["/bin/cp", "-cRL", str(source), str(out)], check=True)
        set_level(out, level)
    except BaseException:
        shutil.rmtree(out, ignore_errors=True)
        raise
    return out


if __name__ == "__main__":
    print(copy(*sys.argv[1:3]))
