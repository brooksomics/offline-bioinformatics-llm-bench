"""Answer key: one correct solution per coding task. test_reference.py checks it by hand."""

import re
from math import comb


def cigar_to_bed(pos, cigar):
    if cigar == "*":
        return None
    span = sum(int(n) for n, op in re.findall(r"(\d+)([MIDNSHP=X])", cigar) if op in "MDN=X")
    return (pos - 1, pos - 1 + span)


def normalize_variant(ref_seq, pos, alleles):
    ref, alt = alleles
    while ref[-1] == alt[-1]:
        ref, alt = ref[:-1], alt[:-1]
        if not ref or not alt:
            pos -= 1
            ref, alt = ref_seq[pos - 1] + ref, ref_seq[pos - 1] + alt
    while min(len(ref), len(alt)) > 1 and ref[0] == alt[0]:
        ref, alt, pos = ref[1:], alt[1:], pos + 1
    return (pos, ref, alt)


def bh_adjust(pvalues):
    n, low, out = len(pvalues), 1.0, [0.0] * len(pvalues)
    order = sorted(range(n), key=lambda i: pvalues[i])
    for rank in range(n, 0, -1):
        i = order[rank - 1]
        low = min(low, pvalues[i] * n / rank)
        out[i] = low
    return out


def longest_orf(seq):
    aas = "FFLLSSSSYY**CC*WLLLLPPPPHHQQRRRRIIIMTTTTNNKKSSRRVVVVAAAADDEEGGGG"
    table = dict(zip((a + b + c for a in "TCAG" for b in "TCAG" for c in "TCAG"), aas, strict=True))
    found = [""]
    for strand in (seq, seq[::-1].translate(str.maketrans("ACGT", "TGCA"))):
        for start in (m.start() for m in re.finditer("ATG", strand)):
            codons = (strand[i : i + 3] for i in range(start, len(strand) - 2, 3))
            protein, stop, _ = "".join(table[c] for c in codons).partition("*")
            found.append(protein if stop else "")
    return min(found, key=lambda p: (-len(p), p))


def introns(gtf_lines):
    exons = {}
    for line in gtf_lines:
        f = line.split("\t")
        if line.startswith("#") or f[2] != "exon":
            continue
        tx = re.search(r'(?:^|;)\s*transcript_id "([^"]*)"', f[8]).group(1)
        exons.setdefault(tx, []).append((int(f[3]) - 1, int(f[4])))
    out = {}
    for tx, ex in exons.items():
        ex.sort()
        out[tx] = [(a[1], b[0]) for a, b in zip(ex, ex[1:], strict=False) if a[1] < b[0]]
    return out


def affine_score(a, b, params):
    match, mismatch, gap_open, gap_extend = params
    first, inf = gap_open + gap_extend, float("-inf")
    best = [0] + [gap_open + gap_extend * j for j in range(1, len(b) + 1)]
    down = [inf] * (len(b) + 1)
    for i, x in enumerate(a, 1):
        prev, best, right = best, [gap_open + gap_extend * i], inf
        down[0] = best[0]
        for j, y in enumerate(b, 1):
            down[j] = max(down[j] + gap_extend, prev[j] + first)
            right = max(right + gap_extend, best[j - 1] + first)
            diagonal = prev[j - 1] + (match if x == y else mismatch)
            best.append(max(diagonal, down[j], right))
    return best[-1]


def dedup_umis(counts):
    todo = sorted(counts, key=lambda u: (-counts[u], u))
    kept = []
    while todo:
        stack = [todo.pop(0)]
        kept.append(stack[0])
        while stack:
            u = stack.pop()
            near = [
                v
                for v in todo
                if sum(x != y for x, y in zip(u, v, strict=True)) == 1 and counts[u] >= 2 * counts[v] - 1
            ]
            stack += near
            todo = [v for v in todo if v not in near]
    return sorted(kept)


def hwe_exact(hets, hom_a, hom_b):
    n, a = hets + hom_a + hom_b, 2 * hom_a + hets
    prob = {h: comb(n, h) * comb(n - h, (a - h) // 2) * 2**h for h in range(a % 2, min(a, 2 * n - a) + 1, 2)}
    return sum(p for p in prob.values() if p <= prob[hets]) / sum(prob.values())


def genomic_to_cds(exons, strand, pos):
    done = 0
    for start, end in sorted(exons, reverse=strand == "-"):
        if start <= pos < end:
            return done + (pos - start if strand == "+" else end - 1 - pos) + 1
        done += end - start
    return None


def liftover(chain, pos):
    t, q = chain["t_start"], chain["q_start"]
    for size, dt, dq in chain["blocks"]:
        if t <= pos < t + size:
            hit = q + pos - t
            return hit if chain["q_strand"] == "+" else chain["q_size"] - 1 - hit
        t, q = t + size + dt, q + size + dq
    return None
