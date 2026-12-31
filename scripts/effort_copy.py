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
            m[hit.start() : hit.end()] = f"else '{level}'".encode().ljust(len(hit[0]) - 3) + b"-%}"
    return len(found)


def copy(source, level, dest=DEST):
    source, out = Path(source), Path(dest) / f"{Path(source).name}-{level}"
    out.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["/bin/cp", "-cR", str(source), str(out)], check=True)
    for path in out.glob("*.gguf"):  # LM Studio names GGUF models after the file
        shard = re.search(r"(-\d{5}-of-\d{5})?\.gguf$", path.name)[0]
        path.rename(out / f"{out.name}{shard}")
    if not edit_mlx(out, level) + sum(edit_gguf(p, level) for p in out.glob("*.gguf")):
        shutil.rmtree(out)
        sys.exit(f"no default effort level found in {source}")
    return out


if __name__ == "__main__":
    print(copy(*sys.argv[1:3]))
