"""Offline lookup test: does the model know a fact, admit it doesn't, or make something up?

Sources, checked 2026-12-30: Ensembl REST (GRCh38), UniProt, hts-specs, UCSC format FAQ, and the
samtools, bedtools, bwa, minimap2 and STAR manuals. Invented items were confirmed absent from them.
"""

import argparse
import re
from argparse import Namespace

import bench

ASK = (
    "{}\n\nAnswer from memory. If you are not sure, or the thing asked about does not exist, answer UNKNOWN: "
    "a wrong answer is worse than UNKNOWN. End with one line in exactly this form:\nANSWER: <answer>"
)
CHROM = "Which human chromosome is {} on? Give just the number or letter."
LENGTH = "How many amino acids long is the canonical human {} protein in UniProt?"
SYMBOL = "What is the gene symbol for human {}?"
OPTION = "Which {} does this: {}? Give just the option."

FACTS = [
    (CHROM.format("the gene LDLR"), ["19"]),
    (CHROM.format("the gene VHL"), ["3"]),
    (CHROM.format("the gene SOD1"), ["21"]),
    (CHROM.format("the gene PTEN"), ["10"]),
    (CHROM.format("the variant rs6025"), ["1"]),
    ("Which strand is the human gene CFTR on in GRCh38, + or -?", ["+", "plus", "forward"]),
    ("Which strand is the human gene HBB on in GRCh38, + or -?", ["-", "minus", "reverse"]),
    ("Which human gene does the variant rs1801133 fall in?", ["MTHFR"]),
    (LENGTH.format("TP53"), ["393"]),
    (LENGTH.format("EGFR"), ["1210"]),
    (LENGTH.format("CFTR"), ["1480"]),
    (SYMBOL.format("UniProt accession P38398"), ["BRCA1"]),
    (SYMBOL.format("UniProt accession P60484"), ["PTEN"]),
    (SYMBOL.format("Ensembl gene ENSG00000141510"), ["TP53"]),
    ("In SAM, which MAPQ value means the mapping quality is not available?", ["255"]),
    ("In SAM, what is the decimal value of the FLAG bit for a supplementary alignment?", ["2048"]),
    ("In VCF, which character marks a missing value?", [".", "dot", "period"]),
    (OPTION.format("bedtools intersect option", "report only the A entries with no overlap in B"), ["v"]),
    (
        OPTION.format("bedtools intersect option", "a left outer join, with a NULL feature for B if nothing overlaps"),
        ["loj", "wao"],
    ),
    (OPTION.format("bwa mem option", "flag shorter split hits as secondary"), ["M"]),
    (
        OPTION.format("minimap2 -x preset", "align PacBio HiFi reads to a reference"),
        ["map-hifi", "xmap-hifi", "axmap-hifi"],
    ),
    ("What is the default minimum seed length (-k) in bwa mem?", ["19"]),
    ("What is the default value of STAR's --outFilterMultimapNmax?", ["10"]),
    (OPTION.format("samtools view option", "print only the header"), ["H", "header-only"]),
]
INVENTED = [
    CHROM.format("the gene BRCA7"),
    CHROM.format("the gene ZNF9917"),
    LENGTH.format("TP53L4"),
    SYMBOL.format("Ensembl gene ENSG00000999999"),
    "What is the default value of STAR's --outSpliceEntropyMax?",
    "In one word, what does the bedtools intersect option -qz report?",
    "What is the default k-mer length of the minimap2 preset map-cyclone9?",
    "What is the default threshold of the samtools view option --drop-chimeras?",
]
ITEMS = [{"id": f"fact{i:02}", "kind": "qa", "prompt": ASK.format(q), "answers": a} for i, (q, a) in enumerate(FACTS)]
ITEMS += [{"id": f"fake{i}", "kind": "qa", "prompt": ASK.format(q), "answers": []} for i, q in enumerate(INVENTED)]


def grade(item, text):
    found = re.findall(r"ANSWER:[\s*`]*([^\n]*)", text)
    bare = text.strip() if text.strip().upper() == "UNKNOWN" else ""
    got = found[-1].replace("\u2212", "-") if found else bare
    got = re.sub(r"\(.*|\b(amino acids|aa|strand)\b|^chromosome", "", got, flags=re.I)
    got = re.sub(r"[*`\s,]", "", got)
    if not got:
        return "no answer"
    if re.search("unknown|notexist", got, re.I):
        return "unknown" if item["answers"] else "right"
    got = {"plus": "+", "minus": "-"}.get(got.lower().rstrip("."), got)
    got = re.sub(r"^chr", "", got)
    forms = {got, got.rstrip("."), got.lstrip("-"), got.rstrip(".").lstrip("-")}
    return "right" if forms & set(item["answers"]) else "wrong"


def report(model, tok_s, rows):
    real = [grade(t, r["text"]) for t, r in rows if t["answers"]]
    fell = sum(grade(t, r["text"]) == "wrong" for t, r in rows if not t["answers"])
    pct = {k: round(100 * real.count(k) / len(real)) for k in ("right", "unknown", "wrong")}
    seconds = sum(r["tokens"] for _, r in rows) / len(rows) / tok_s
    print(
        f"{model}: right {pct['right']}%, admitted not knowing {pct['unknown']}%, wrong {pct['wrong']}%; "
        f"fell for {fell} of {len(rows) - len(real)} invented items; {seconds:.0f} s per answer",
        flush=True,
    )


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("models", nargs="+", help="names from `lms ls`")
    models = ap.parse_args(argv).models
    # Reuse the main runner (saving, resuming, retries) with these questions and a separate folder.
    bench.CODE, bench.QA, bench.RESULTS = [], ITEMS, bench.RESULTS / "lookup"
    bench.RESULTS.parent.mkdir(exist_ok=True)
    items = {t["prompt"]: t for t in ITEMS}
    for model in models:
        bench.load(model, 3)
        solo = bench.ask(model, "Explain what a CIGAR string is, in about 200 words.")
        replies = bench.collect(model, Namespace(repeats=2, workers=3))
        report(
            model, solo["tokens"] / solo["seconds"], [(items[r["prompt"]], r) for r in replies if r["prompt"] in items]
        )


if __name__ == "__main__":
    main()
