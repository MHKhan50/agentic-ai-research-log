"""Metrics for the hotword study: wrong list words inserted, and output loops.

An inserted list word is any occurrence of a list term in the transcript beyond what the reference contains: a term
absent from the reference counts every time it appears, and a term the speaker said n times counts only from its
(n+1)th appearance. Each repeat counts separately. All 26 study terms are checked in every arm, so arms are compared
on the same vocabulary.
"""
from __future__ import annotations

from typing import Dict, List, Sequence, Tuple

from urdu_text import normalize_urdu, words


def count_term(variants: Sequence[str], text: str) -> Tuple[int, str]:
    """Occurrences of a term (any spelling variant) in text, without counting one span twice.

    Longer variants are matched first and their spans removed, so "فزیو تھراپی" is not also counted as "فزیو".
    Returns the count and the text with matched spans removed.
    """
    padded = " " + normalize_urdu(text) + " "
    total = 0
    for v in sorted({normalize_urdu(x) for x in variants if normalize_urdu(x)}, key=len, reverse=True):
        needle = " " + v + " "
        while needle in padded:
            total += 1
            padded = padded.replace(needle, " ", 1)
    return total, padded


def list_insertions(reference: str, hypothesis: str, term_variants: Dict[str, List[str]]) -> Dict[str, int]:
    """Inserted count per term (only terms with at least one insertion are returned)."""
    out: Dict[str, int] = {}
    ref_left, hyp_left = reference, hypothesis
    for term in sorted(term_variants, key=lambda t: max(len(v) for v in term_variants[t]), reverse=True):
        r, ref_left = count_term(term_variants[term], ref_left)
        h, hyp_left = count_term(term_variants[term], hyp_left)
        if h > r:
            out[term] = h - r
    return out


def has_loop(text: str, max_group: int = 4, min_repeats: int = 3) -> bool:
    """True if a group of 1 to max_group words repeats back to back at least min_repeats times.

    Catches "MRI MRI MRI" as well as cycles such as "x y z x y z x y z".
    """
    tokens = words(text)
    for n in range(1, max_group + 1):
        for start in range(0, len(tokens) - n * min_repeats + 1):
            group = tokens[start:start + n]
            if all(tokens[start + k * n:start + (k + 1) * n] == group for k in range(1, min_repeats)):
                return True
    return False


def any_output(text: str) -> bool:
    return bool(words(text))
