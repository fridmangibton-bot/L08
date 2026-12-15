# /// script
# requires-python = ">=3.10"
# dependencies = ["matplotlib"]
# ///
"""Confusion matrices vs human labels. Usage: uv run confusion.py"""
import csv

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

rd = lambda p: list(csv.DictReader(open(p, encoding="utf-8")))
key = {r["id"]: (r["text"], r["noise"], float(r["level"])) for r in rd("results/human_key.csv")}
A = {(r["text"], r["noise"], float(r["level"])): r for r in rd("results/A.csv")}
data = []  # (human, judge, cosine)
for h in rd("results/human.csv"):
    a = A[key[h["id"]]]
    data.append((h["human_kept"].strip().lower() == "yes",
                 a["meaning_preserved"] == "True", float(a["cosine_sim"]) >= 0.85))


def stats(idx):
    tp = sum(d[0] and d[idx] for d in data)
    fp = sum(not d[0] and d[idx] for d in data)
    fn = sum(d[0] and not d[idx] for d in data)
    tn = sum(not d[0] and not d[idx] for d in data)
    div = lambda a, b: a / b if b else float("nan")
    return dict(TP=tp, FP=fp, FN=fn, TN=tn, accuracy=div(tp + tn, len(data)),
                precision=div(tp, tp + fp), recall=div(tp, tp + fn))


S = {"Judge (meaning_preserved)": stats(1), "Cosine ≥ 0.85": stats(2)}
md = [f"# Confusion vs human labels (n={len(data)}, positive = meaning kept)\n"]
for name, s in S.items():
    md += [f"## {name}\n", "| | pred kept | pred not kept |", "|---|---|---|",
           f"| human kept | TP={s['TP']} | FN={s['FN']} |",
           f"| human not kept | FP={s['FP']} | TN={s['TN']} |", "",
           f"accuracy={s['accuracy']:.2f}, precision={s['precision']:.2f}, "
           f"recall={s['recall']:.2f}\n"]
open("results/confusion.md", "w", encoding="utf-8").write("\n".join(md))

fig, axes = plt.subplots(1, 2, figsize=(9, 4))
for ax, (name, s) in zip(axes, S.items()):
    ax.imshow([[s["TP"], s["FN"]], [s["FP"], s["TN"]]], cmap="Blues", vmin=0, vmax=len(data))
    for (i, j), lab in zip([(0, 0), (0, 1), (1, 0), (1, 1)], ["TP", "FN", "FP", "TN"]):
        ax.text(j, i, f"{lab}\n{s[lab]}", ha="center", va="center", fontsize=14)
    ax.set(title=f"{name}\nacc={s['accuracy']:.2f} prec={s['precision']:.2f} "
           f"rec={s['recall']:.2f}", xticks=[0, 1], yticks=[0, 1],
           xticklabels=["pred kept", "pred not kept"],
           yticklabels=["human kept", "human not kept"])
fig.tight_layout()
fig.savefig("results/confusion.png", dpi=150)
pass
