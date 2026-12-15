# /// script
# requires-python = ">=3.10"
# ///
"""Pick 10 rows of results/A.csv (seed 1) for human rating. Usage: uv run pick_human.py"""
import csv
import json
import random

rows = [r for r in csv.DictReader(open("results/A.csv", encoding="utf-8"))
        if r["meaning_preserved"] != "REFUSED"]
pick = random.Random(1).sample(rows, 10)
finals = {}
for line in open("runs/log-A.jsonl", encoding="utf-8"):
    d = json.loads(line)
    if d.get("step") == "translator-en":
        finals[(d["text"], d["noise"], d["level"])] = d["output"]
with open("results/human.csv", "w", newline="", encoding="utf-8") as f, \
        open("results/human_key.csv", "w", newline="", encoding="utf-8") as g:
    w, k = csv.writer(f), csv.writer(g)
    w.writerow(["id", "original", "final", "human_kept"])
    k.writerow(["id", "text", "noise", "level"])
    for i, r in enumerate(pick, 1):
        key = (r["text"], r["noise"], float(r["level"]))
        orig = open(f"texts/{r['text']}.txt", encoding="utf-8").read().strip()
        w.writerow([i, orig, finals[key], ""])
        k.writerow([i, *key])
print(open("results/human_key.csv").read())
