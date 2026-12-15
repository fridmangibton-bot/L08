# Evals: noisy round-trip translation (EN→FR→HE→EN)

## 1. Setup
- **Agents:** `translator-fr` (EN→FR), `translator-he` (FR→HE), `translator-en` (HE→EN), each a `claude -p` call with a system prompt, model **haiku**. The judge uses **sonnet** and gets original + final + cosine/Levenshtein metrics.
- **Prompts:** version A = one-line "translate, output only the translation" ([`versions/A`](versions/A)); version B = role + silently list names/numbers/dates/negations + check + output only ([`versions/B`](versions/B)); same [judge](versions/judge.md).
- **Test set:** 4 English texts of 82–95 words ([`texts/`](texts)): abstract, news item, informal blog, report with a date and a name.
- **Noise grid:** none, char 20%, char 40%, word 20%, word 40%; seed 42, applied only before `translator-fr` ([`noise.py`](noise.py)). 20 loops per version, logs in [`runs/`](runs).

## 2. Results
Mean judge score (1–5) / cosine, REFUSED rows excluded (A: `t1 word 0.4`, B: `t1 char 0.4`):

| noise | A judge | B judge | A cos | B cos |
|---|---|---|---|---|
| none | 2.75 | 4.00 | 0.88 | 0.96 |
| char 20% | 2.25 | 2.50 | 0.85 | 0.87 |
| char 40% | 1.50 | 1.67 | 0.71 | 0.77 |
| word 20% | 1.25 | 1.00 | 0.59 | 0.39 |
| word 40% | 1.00 | 1.00 | 0.47 | 0.22 |

- Data: [`A.csv`](results/A.csv), [`B.csv`](results/B.csv); plot: [`noise-A.png`](results/noise-A.png) (word noise hurts more than char noise).
- Judge vs 10 human labels: judge 10/10 correct, cosine≥0.85 9/10 (one FP, id 9) — [`confusion.md`](results/confusion.md).
- A vs B (18 pairs, one-sided permutation test): judge +0.33, p=0.122; cosine −0.065, p=0.854. **H0 not rejected** — [`ab.md`](results/ab.md).

## 3. When does each metric lie?
- **Cosine:** high when typos or a changed name/negation leave the topic intact (id 9: 0.868 but meaning lost); low for a faithful but reworded translation.
- **Levenshtein:** measures surface text, so a lost "not" barely moves it, and it even rose under 20% char noise (0.68→0.74).
- **Judge:** one sample from one model on a coarse scale; it gave a clean run a 2 while marking it preserved, and its agreement with humans rests on only 10 labels.

## 4. 10/90 audit (from the logs, which hold the per-step split the CSVs lack)
| | calls | input tok | output tok | cost |
|---|---|---|---|---|
| **Product:** A translators | 58 | 94.7k | 44.5k | $0.041 (8%) |
| **Testing:** judge A+B | 38 | 57.7k | 16.9k | $0.400 |
| Testing: B translators | 57 | 226.5k | 62.1k | $0.067 |
| Testing: refused/failed calls | 3 | n/a | n/a | $0.013 |
| **Testing total** | | 284k+ | 79k+ | **$0.479 (92%)** |

Token counts include cache tokens. Testing is about 92% of the cost, mostly because sonnet judges the output of cheap haiku calls.

## 5. Limits
Only 4 texts, 10 human labels (2 positives), and 1 repeat per cell, so no run-to-run variance is known. Two loops were refused. The judge is the same model family as the translators.

## 6. Next steps
1. Add more texts and repeat each cell 3×, so the A/B test has the power to detect an effect.
2. Label 30+ rows by hand, balanced between kept and lost.
3. Check why B's cosine is much lower under word noise (0.39 vs 0.59 at 20%) while it is higher with no noise or char noise.
4. Handle refusals, for example by retrying or logging them as their own outcome.
5. Try cheaper judging: haiku as judge, or sonnet only when cosine and Levenshtein disagree.
