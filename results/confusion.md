# Confusion vs human labels (n=10, positive = meaning kept)

## Judge (meaning_preserved)

| | pred kept | pred not kept |
|---|---|---|
| human kept | TP=2 | FN=0 |
| human not kept | FP=0 | TN=8 |

accuracy=1.00, precision=1.00, recall=1.00

## Cosine ≥ 0.85

| | pred kept | pred not kept |
|---|---|---|
| human kept | TP=2 | FN=0 |
| human not kept | FP=1 | TN=7 |

accuracy=0.90, precision=0.67, recall=1.00
