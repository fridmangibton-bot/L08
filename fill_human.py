# /// script
# requires-python = ">=3.10"
# ///
import csv
labels = dict(zip(map(str, range(1, 11)), "yes no no no no no yes no no no".split()))
rows = list(csv.reader(open("results/human.csv", newline="", encoding="utf-8")))
for r in rows[1:]:
    r[3] = labels[r[0]]
csv.writer(open("results/human.csv", "w", newline="", encoding="utf-8")).writerows(rows)
print([(r[0], r[3]) for r in rows[1:]], len(rows))
