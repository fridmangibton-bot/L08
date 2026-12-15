# /// script
# requires-python = ">=3.10"
# dependencies = ["matplotlib"]
# ///
"""Plot mean metrics vs noise level. Usage: uv run plot.py [A]"""
import csv
import sys
from collections import defaultdict

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ver = sys.argv[1] if len(sys.argv) > 1 else "A"
rows = [r for r in csv.DictReader(open(f"results/{ver}.csv", encoding="utf-8"))
        if r["meaning_preserved"] != "REFUSED" and r["cosine_sim"]]
METRICS = [("cosine_sim", "cosine_sim", 1), ("levenshtein_sim", "levenshtein_sim", 1),
           ("judge_score", "judge_score / 5", 5)]
acc = defaultdict(list)  # (kind, level, metric) -> values
for r in rows:
    for kind in ("char", "word"):
        if r["noise"] in (kind, "none"):  # the no-noise baseline is the x=0 point of both
            for m, _, d in METRICS:
                acc[(kind, float(r["level"]) if r["noise"] == kind else 0.0, m)].append(
                    float(r[m]) / d)
mean = {k: sum(v) / len(v) for k, v in acc.items()}

fig, axes = plt.subplots(1, 2, figsize=(11, 4.5), sharey=True)
for ax, kind in zip(axes, ("char", "word")):
    levels = sorted({l for (k, l, _) in mean if k == kind})
    for m, label, _ in METRICS:
        ax.plot([l * 100 for l in levels], [mean[(kind, l, m)] for l in levels],
                marker="o", label=label)
    ax.set(title=f"{kind.capitalize()} noise", xlabel="Noise level (%)", ylim=(0, 1),
           xticks=[0, 20, 40])
    ax.grid(alpha=0.3)
axes[0].set_ylabel("Score (mean over texts)")
axes[1].legend(loc="upper right")
fig.suptitle(f"Round-trip EN→FR→HE→EN quality vs noise (version {ver})")
fig.tight_layout()
fig.savefig(f"results/noise-{ver}.png", dpi=150)
print({f"{k[0]} {int(k[1]*100)}% {k[2]}": round(v, 3) for k, v in sorted(mean.items())})
print({k: len(v) for k, v in acc.items() if k[2] == "judge_score"})
