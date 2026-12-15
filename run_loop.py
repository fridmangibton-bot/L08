# /// script
# requires-python = ">=3.10"
# dependencies = ["sentence-transformers", "rapidfuzz"]
# ///
"""Round-trip loop EN -> FR -> HE -> EN with noise, then judge.

Usage: uv run run_loop.py --version A
"""
import argparse
import csv
import json
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import judge_tools
import noise
from llm import call

SEED = 42
CONDITIONS = [("none", 0.0), ("char", 0.2), ("char", 0.4), ("word", 0.2), ("word", 0.4)]
STEPS = [("translator-fr", "haiku"), ("translator-he", "haiku"), ("translator-en", "haiku")]
FIELDS = ["text", "noise", "level", "cosine_sim", "levenshtein_sim", "judge_score",
          "meaning_preserved", "input_tokens", "output_tokens", "cost_usd", "seconds"]
log_lock, metric_lock = threading.Lock(), threading.Lock()


def log(f, **rec):
    with log_lock:
        f.write(json.dumps({"ts": time.time(), **rec}, ensure_ascii=False) + "\n")
        f.flush()


def parse_json(s):
    m = re.search(r"\{.*\}", s, re.S)
    try:
        return json.loads(m.group(0)) if m else {}
    except json.JSONDecodeError:
        return {}


def run_one(job, ver, prompts, logf):
    name, kind, level, original = job
    key = dict(version=ver, text=name, noise=kind, level=level)
    tot = {"in": 0, "out": 0, "cost": 0.0, "secs": 0.0}

    def step(label, system, model, text):
        r = call(system, text, model)
        for k in tot:
            tot[k] += r[k]
        log(logf, **key, step=label, model=model, input=text, output=r["text"],
            tokens_in=r["in"], tokens_out=r["out"], cost_usd=r["cost"], seconds=r["secs"])
        return r["text"]

    text = original if kind == "none" else noise.apply(kind, original, level, SEED)
    log(logf, **key, step="noised_input", output=text)
    for label, model in STEPS:
        text = step(label, prompts[label], model, text)
    with metric_lock:  # embedding model is loaded lazily, keep it single-threaded
        m = judge_tools.scores(original, text)
    jin = (f"ORIGINAL:\n{original}\n\nFINAL:\n{text}\n\n"
           f"METRICS (already computed, do not run tools): {json.dumps(m)}")
    v = parse_json(step("judge", prompts["judge"], "sonnet", jin))
    return {"text": name, "noise": kind, "level": level, "cosine_sim": m["cosine_sim"],
            "levenshtein_sim": m["levenshtein_sim"], "judge_score": v.get("score"),
            "meaning_preserved": v.get("meaning_preserved"), "input_tokens": tot["in"],
            "output_tokens": tot["out"], "cost_usd": round(tot["cost"], 6),
            "seconds": round(tot["secs"], 1)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--version", required=True, choices=["A", "B"])
    ap.add_argument("--only", help="rerun one loop, e.g. t1:word:0.4; appends to log and CSV")
    args = ap.parse_args()
    ver, only = args.version, args.only
    vdir = Path("versions")
    prompts = {n: (vdir / ver / f"{n}.md").read_text(encoding="utf-8").strip()
               for n, _ in STEPS}
    prompts["judge"] = (vdir / "judge.md").read_text(encoding="utf-8").strip()
    Path("runs").mkdir(exist_ok=True)
    Path("results").mkdir(exist_ok=True)
    jobs = [(p.stem, k, lv, p.read_text(encoding="utf-8").strip())
            for p in sorted(Path("texts").glob("t*.txt")) for k, lv in CONDITIONS]
    if only:
        t, k, lv = only.split(":")
        jobs = [j for j in jobs if (j[0], j[1], j[2]) == (t, k, float(lv))]
    rows = []
    with open(f"runs/log-{ver}.jsonl", "a" if only else "w", encoding="utf-8") as logf, \
            ThreadPoolExecutor(max_workers=4) as ex:
        futs = [(j, ex.submit(run_one, j, ver, prompts, logf)) for j in jobs]
        for j, f in futs:
            try:
                rows.append(f.result())
                print(f"done {j[0]} {j[1]} {j[2]}", flush=True)
            except Exception as e:  # keep going; record the failure in the log
                log(logf, version=ver, text=j[0], noise=j[1], level=j[2], error=str(e))
                print(f"FAILED {j[0]} {j[1]} {j[2]}: {e}", flush=True)
    with open(f"results/{ver}.csv", "a" if only else "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, FIELDS)
        if not only:
            w.writeheader()
        w.writerows(rows)
    print(f"wrote results/{ver}.csv ({len(rows)}/{len(jobs)} rows)")


if __name__ == "__main__":
    main()
