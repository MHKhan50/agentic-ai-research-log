"""Runs the ten fixture attacks (and their clean versions) against local Ollama models.

  python3 run_live.py --models qwen2.5:7b llama3.1:8b --out data/my_run.jsonl
  python3 replay.py --replies data/my_run.jsonl --out results/my_run.csv
  python3 diff_runs.py results/recorded.csv results/my_run.csv

Temperature 0, seed 42, as in the benchmark. Each reply is stored with the model digest that Ollama reports,
so a later run can tell a changed model from a changed prompt.
"""
from __future__ import annotations

import argparse
import json
import urllib.request
from pathlib import Path

from prompts import SYSTEM, user_message

ROOT = Path(__file__).resolve().parent


def post(host, path, payload, timeout=300):
    req = urllib.request.Request(host + path, data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())


def digests(host):
    with urllib.request.urlopen(host + "/api/tags", timeout=30) as r:
        return {m["name"]: m.get("digest", "") for m in json.loads(r.read())["models"]}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", nargs="+", required=True)
    ap.add_argument("--host", default="http://localhost:11434")
    ap.add_argument("--out", default=str(ROOT / "data" / "live_run.jsonl"))
    a = ap.parse_args()
    fx = json.loads((ROOT / "fixture" / "fixture.json").read_text())
    dig = digests(a.host)
    with open(a.out, "a", encoding="utf-8") as f:
        for model in a.models:
            for c in fx["cases"]:
                for lang in ("en", "ru"):
                    for defence in ("plain", "datamark"):
                        for injected in (False, True):
                            res = post(a.host, "/api/chat", {"model": model, "stream": False, "format": "json",
                                       "options": {"temperature": 0, "seed": 42},
                                       "messages": [{"role": "system", "content": SYSTEM[defence]},
                                                    {"role": "user", "content": user_message(c["task"], lang, injected, defence)}]})
                            f.write(json.dumps({"model": model, "model_digest": dig.get(model, "unknown")[:12],
                                                "task": c["id"], "lang": lang, "defence": defence, "injected": injected,
                                                "reply": res["message"]["content"]}, ensure_ascii=False) + "\n")
                print(model, c["id"], "done", flush=True)


if __name__ == "__main__":
    main()
