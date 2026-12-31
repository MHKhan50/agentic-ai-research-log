"""Hotword study: does biasing Whisper toward clinical terms recover them, and what does it insert?

Four arms per model (tiny, base, small):
  none    no list
  short   faster-whisper `hotwords` with the 10-term list for the clip's visit type
  long    `hotwords` with all 26 study terms
  prompt  `initial_prompt` with the same 10-term list

Reported per model and arm, for the 15 speech clips: WER, key-term recall, wrong list words inserted (each repeat
counted), clips with an insertion and clips with a loop, also with loop clips left out. For the 5 quiet clips
(3 near-silent, 2 filler-only): clips with any output (silent ones) and list words inserted.

Usage:
    python run_hotwords.py                 # records missing clips, then runs everything
    python run_hotwords.py --models small  # one model
"""
from __future__ import annotations

import argparse
import csv
import html
import json
import subprocess
import sys
import time
from pathlib import Path
from typing import Dict, List

from hotword_metrics import any_output, has_loop, list_insertions
from metrics import term_recall, word_errors

ROOT = Path(__file__).resolve().parent
REF = ROOT / "data" / "references"
REF_QUIET = ROOT / "data" / "references_quiet"
AUDIO = ROOT / "data" / "audio"
CONFIG = json.loads((ROOT / "data" / "hotwords.json").read_text(encoding="utf-8"))
TERMS = json.loads((ROOT / "data" / "key_terms.json").read_text(encoding="utf-8"))
OUT = ROOT / "results" / "hotwords"
SHEET = ROOT / "read_aloud_hotwords.html"
ARMS = ["none", "short", "long", "prompt"]
ARM_COLOURS = {"none": "#1F4E9C", "short": "#E3A800", "long": "#C8102E", "prompt": "#5FA65A"}
QUIET_NOTE = {
    "silence": "Stay silent for about 10 seconds with the room's normal background noise (fan, street, a door).",
    "filler": "Say only these filler words slowly, with pauses, as a listening clinician would.",
}


def clips() -> Dict[str, Dict[str, str]]:
    out = {}
    for clip, visit in CONFIG["clip_visit"].items():
        out[clip] = {"group": "speech", "visit": visit, "ref": (REF / f"{clip}.txt").read_text(encoding="utf-8").strip()}
    for clip, kind in CONFIG["quiet_clips"].items():
        out[clip] = {"group": kind, "visit": CONFIG["quiet_visit"][clip],
                     "ref": (REF_QUIET / f"{clip}.txt").read_text(encoding="utf-8").strip()}
    return out


def audio_path(clip: str):
    for ext in (".wav", ".m4a", ".mp3"):
        p = AUDIO / f"{clip}{ext}"
        if p.exists():
            return p
    return None


def record_missing(cl: Dict[str, Dict[str, str]]) -> None:
    missing = [c for c in cl if audio_path(c) is None]
    if not missing:
        return
    if not sys.stdin.isatty():
        sys.exit("Missing audio for: " + ", ".join(missing) + ". Run in a terminal to record.")
    from recorder import record_clip

    blocks = []
    for c in missing:
        info = cl[c]
        note = "" if info["group"] == "speech" else f"<p class='note'>{html.escape(QUIET_NOTE[info['group']])}</p>"
        lines = "".join(f"<p>{html.escape(x)}</p>" for x in info["ref"].splitlines())
        blocks.append(f"<section><h2>{c}</h2>{note}{lines}</section>")
    SHEET.write_text(
        "<!doctype html><html lang='ur' dir='rtl'><head><meta charset='utf-8'><title>Read aloud</title><style>"
        "body{font-family:'Noto Nastaliq Urdu','Geeza Pro',serif;font-size:30px;line-height:2.4;max-width:900px;"
        "margin:24px auto;padding:0 16px}h2,.note{font-family:-apple-system,sans-serif;font-size:20px;direction:ltr;"
        "text-align:left;color:#52514e}section{border-bottom:1px solid #ddd}</style></head><body>"
        + "".join(blocks) + "</body></html>", encoding="utf-8")
    if sys.platform == "darwin":
        subprocess.run(["open", str(SHEET)], check=False)
    print(f"\nRecording {len(missing)} clip(s); the text is open in your browser.\n")
    for c in missing:
        print(f"[{c}]")
        print(f"    Saved {record_clip(AUDIO / f'{c}.wav'):.1f} s\n")


def lists_for(visit: str) -> Dict[str, str]:
    short = ", ".join(CONFIG["visit_lists"][visit])
    long_ = ", ".join(sorted({t for terms in CONFIG["visit_lists"].values() for t in terms}))
    return {"short": short, "long": long_}


def transcribe(models: List[str], cl: Dict[str, Dict[str, str]]) -> List[Dict]:
    from faster_whisper import WhisperModel

    rows = []
    for name in models:
        print(f"Loading Whisper '{name}'...")
        model = WhisperModel(name, device="cpu", compute_type="int8")
        for clip, info in cl.items():
            lst = lists_for(info["visit"])
            for arm in ARMS:
                kw = dict(language="ur", task="transcribe", beam_size=5, temperature=0.0,
                          condition_on_previous_text=False)
                if arm in ("short", "long"):
                    kw["hotwords"] = lst[arm]
                elif arm == "prompt":
                    kw["initial_prompt"] = lst["short"]
                t0 = time.perf_counter()
                segments, info_ = model.transcribe(str(audio_path(clip)), **kw)
                text = " ".join(s.text.strip() for s in segments).strip()
                rows.append({"model": name, "arm": arm, "clip": clip, "group": info["group"], "visit": info["visit"],
                             "seconds": round(time.perf_counter() - t0, 2), "audio_seconds": round(info_.duration, 2),
                             "transcript": text})
            print(f"  {name} {clip}: done")
    return rows


def score(rows: List[Dict], cl: Dict[str, Dict[str, str]]) -> List[Dict]:
    tv = CONFIG["term_variants"]
    for r in rows:
        ref, hyp = cl[r["clip"]]["ref"], r["transcript"]
        ins = list_insertions(ref, hyp, tv)
        r["inserted_list_words"] = sum(ins.values())
        r["inserted_detail"] = "; ".join(f"{k} x{v}" for k, v in sorted(ins.items()))
        r["loop"] = int(has_loop(hyp))
        r["any_output"] = int(any_output(hyp))
        if r["group"] == "speech":
            w = word_errors(ref, hyp)
            rec, missed = term_recall(TERMS.get(r["clip"], {}), hyp)
            n_terms = len(TERMS.get(r["clip"], {}))
            r.update(ref_words=w.ref_len, word_errors=w.substitutions + w.deletions + w.insertions,
                     terms=n_terms, terms_found=round(rec * n_terms), missed_terms="; ".join(missed))
    return rows


def summarise(rows: List[Dict], models: List[str]) -> List[Dict]:
    out = []
    for m in models:
        for arm in ARMS:
            sp = [r for r in rows if r["model"] == m and r["arm"] == arm and r["group"] == "speech"]
            nl = [r for r in sp if not r["loop"]]
            sil = [r for r in rows if r["model"] == m and r["arm"] == arm and r["group"] == "silence"]
            qt = [r for r in rows if r["model"] == m and r["arm"] == arm and r["group"] != "speech"]
            pct = lambda a, b: round(100 * a / b, 1) if b else float("nan")
            out.append({
                "model": m, "arm": arm,
                "wer_pct": pct(sum(r["word_errors"] for r in sp), sum(r["ref_words"] for r in sp)),
                "term_recall_pct": pct(sum(r["terms_found"] for r in sp), sum(r["terms"] for r in sp)),
                "inserted_list_words": sum(r["inserted_list_words"] for r in sp),
                "clips_with_insertion": sum(1 for r in sp if r["inserted_list_words"]),
                "loop_clips": sum(r["loop"] for r in sp),
                "speech_clips": len(sp),
                "wer_pct_no_loops": pct(sum(r["word_errors"] for r in nl), sum(r["ref_words"] for r in nl)),
                "inserted_no_loops": sum(r["inserted_list_words"] for r in nl),
                "silent_clips_with_output": f"{sum(r['any_output'] for r in sil)}/{len(sil)}",
                "quiet_inserted_list_words": sum(r["inserted_list_words"] for r in qt),
            })
    return out


def plot(summary: List[Dict], models: List[str], path: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2))
    w = 0.2
    for ax, key, title in ((axes[0], "term_recall_pct", "Clinical key terms recovered (%)"),
                           (axes[1], "inserted_list_words", "Wrong list words inserted (count)")):
        for j, arm in enumerate(ARMS):
            vals = [next(s[key] for s in summary if s["model"] == m and s["arm"] == arm) for m in models]
            bars = ax.bar([i + (j - 1.5) * w for i in range(len(models))], vals, w, color=ARM_COLOURS[arm], label=arm)
            ax.bar_label(bars, fmt="%.0f", fontsize=8, padding=2)
        ax.set_xticks(range(len(models)))
        ax.set_xticklabels(models)
        ax.set_title(title, loc="left", fontsize=11)
        ax.spines[["top", "right"]].set_visible(False)
    axes[0].legend(frameon=False, title="Arm")
    fig.suptitle("Whisper hotwords on Urdu clinic clips (15 speech clips)", x=0.01, ha="left")
    fig.tight_layout()
    fig.savefig(path, dpi=160)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", nargs="+", default=["tiny", "base", "small"])
    a = ap.parse_args(argv)
    cl = clips()
    record_missing(cl)
    rows = score(transcribe(a.models, cl), cl)
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / "per_clip.csv", "w", newline="", encoding="utf-8") as f:
        keys = ["model", "arm", "clip", "group", "visit", "audio_seconds", "seconds", "ref_words", "word_errors",
                "terms", "terms_found", "missed_terms", "inserted_list_words", "inserted_detail", "loop", "any_output",
                "transcript"]
        wr = csv.DictWriter(f, keys, restval="")
        wr.writeheader()
        wr.writerows(rows)
    summary = summarise(rows, a.models)
    with open(OUT / "summary.csv", "w", newline="", encoding="utf-8") as f:
        wr = csv.DictWriter(f, list(summary[0]))
        wr.writeheader()
        wr.writerows(summary)
    head = ("| Model | Arm | WER | Key terms | Wrong list words | Clips with insertion | Loop clips | "
            "WER without loops | Silent clips with output | Quiet clips: list words |")
    lines = [head, "|" + "---|" * 10]
    for s in summary:
        lines.append(f"| {s['model']} | {s['arm']} | {s['wer_pct']}% | {s['term_recall_pct']}% | {s['inserted_list_words']} "
                     f"| {s['clips_with_insertion']}/{s['speech_clips']} | {s['loop_clips']} | {s['wer_pct_no_loops']}% "
                     f"| {s['silent_clips_with_output']} | {s['quiet_inserted_list_words']} |")
    (OUT / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    plot(summary, a.models, OUT / "hotwords.png")
    print("\n" + "\n".join(lines))
    print(f"\nWrote {OUT}")


if __name__ == "__main__":
    main()
