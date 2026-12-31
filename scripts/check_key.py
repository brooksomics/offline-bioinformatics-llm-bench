"""Check the answer key against outside tools: python3 -m scripts.check_key (needs bcftools and Rscript)"""

import functools
import subprocess
import sys
import tempfile
from pathlib import Path

import reference
from tasks import CODE

CASES = {t["id"]: t["cases"] for t in CODE}


def run(*cmd):
    return subprocess.run(cmd, check=True, capture_output=True, text=True).stdout


def report(name, pairs):
    differ = sum(a != b for a, b in pairs)
    print(f"{name}: {len(pairs)} compared, {differ} differ")
    return differ


def bcftools_norm(work):
    cases = CASES["normalize_variant"]
    (work / "ref.fa").write_text("".join(f">c{i}\n{ref}\n" for i, (ref, _, _) in enumerate(cases)))
    head = "##fileformat=VCFv4.2\n" + "".join(f"##contig=<ID=c{i},length={len(c[0])}>\n" for i, c in enumerate(cases))
    body = "".join(f"c{i}\t{pos}\t.\t{a}\t{b}\t.\t.\t.\n" for i, (_, pos, (a, b)) in enumerate(cases))
    (work / "in.vcf").write_text(head + "#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\n" + body)
    out = run("bcftools", "norm", "-f", str(work / "ref.fa"), str(work / "in.vcf"))
    rows = [line.split("\t") for line in out.splitlines() if not line.startswith("#")]
    return [((int(r[1]), r[3], r[4]), reference.normalize_variant(*c)) for r, c in zip(rows, cases, strict=True)]


def r_p_adjust():
    cases = [c for c in CASES["bh_adjust"] if c[0]]
    code = "\n".join(f'cat(sprintf("%.8f", p.adjust(c({",".join(map(str, c[0]))}), "BH")), "\\n")' for c in cases)
    rows = [line.split() for line in run("Rscript", "-e", code).splitlines()]
    return [(row, [f"{p:.8f}" for p in reference.bh_adjust(*c)]) for row, c in zip(rows, cases, strict=True)]


def brute_affine(a, b, params):
    """Try every alignment by plain recursion, sharing no code with the reference's three matrices."""
    match, mismatch, gap_open, extend = params

    @functools.cache
    def go(i, j, state):
        options = [0] if i == len(a) and j == len(b) else []
        if i < len(a) and j < len(b):
            options.append((match if a[i] == b[j] else mismatch) + go(i + 1, j + 1, "M"))
        if i < len(a):
            options.append(extend + (0 if state == "D" else gap_open) + go(i + 1, j, "D"))
        if j < len(b):
            options.append(extend + (0 if state == "I" else gap_open) + go(i, j + 1, "I"))
        return max(options)

    return go(0, 0, "M")


def main():
    with tempfile.TemporaryDirectory() as tmp:
        differ = report("normalize_variant vs bcftools norm", bcftools_norm(Path(tmp)))
    differ += report("bh_adjust vs R p.adjust", r_p_adjust())
    affine = [(brute_affine(*c), reference.affine_score(*c)) for c in CASES["affine_score"]]
    return differ + report("affine_score vs plain recursion", affine)


if __name__ == "__main__":
    sys.exit(bool(main()))
