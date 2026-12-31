from __future__ import annotations

import json
from pathlib import Path

from hotword_metrics import any_output, count_term, has_loop, list_insertions

ROOT = Path(__file__).resolve().parent
TV = json.loads((ROOT / "data" / "hotwords.json").read_text(encoding="utf-8"))["term_variants"]


def test_term_counted_once_per_span_across_scripts() -> None:
    assert count_term(TV["physiotherapy"], "فزیو تھراپی اور physiotherapy")[0] == 2
    assert count_term(TV["MRI"], "ایم آر آئی کروائیں")[0] == 1


def test_term_absent_from_reference_counts_every_repeat() -> None:
    ins = list_insertions("کمر میں درد ہے", "کمر میں درد ہے MRI MRI", TV)
    assert ins == {"MRI": 2}


def test_term_said_once_counts_only_extra_occurrences() -> None:
    ref = "ایکسرے کروائیں"
    assert list_insertions(ref, "ایکسرے کروائیں", TV) == {}
    assert list_insertions(ref, "ایکسرے ایکسرے کروائیں", TV) == {"X-ray": 1}


def test_loop_detects_single_word_and_cycles() -> None:
    assert has_loop("mri mri mri")
    assert has_loop("x-ray mri sugar x-ray mri sugar x-ray mri sugar")
    assert not has_loop("mri x-ray mri x-ray")
    assert not has_loop("درد ہے اور سوجن ہے")


def test_any_output_on_silence() -> None:
    assert not any_output("  ۔ ")
    assert any_output("ہمم")


def test_every_list_has_ten_known_terms() -> None:
    cfg = json.loads((ROOT / "data" / "hotwords.json").read_text(encoding="utf-8"))
    for terms in cfg["visit_lists"].values():
        assert len(terms) == 10 and all(t in cfg["term_variants"] for t in terms)
    for clip in cfg["clip_visit"]:
        assert (ROOT / "data" / "references" / f"{clip}.txt").exists()
