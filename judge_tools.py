# /// script
# requires-python = ">=3.10"
# dependencies = ["sentence-transformers", "rapidfuzz"]
# ///
"""Similarity tools for judging translations.

Usage:
    uv run judge_tools.py FILE_A FILE_B   # prints JSON with the three scores
    uv run judge_tools.py --demo          # table for the ORIG / R1 / R3 test pairs
"""
import argparse
import json
from functools import lru_cache

from rapidfuzz.distance import Levenshtein

MODEL_NAME = "paraphrase-multilingual-MiniLM-L12-v2"


def levenshtein_sim(a, b):
    """1 - edit_distance / max(len(a), len(b)); 1.0 means identical."""
    longest = max(len(a), len(b))
    if longest == 0:
        return 1.0
    return 1 - Levenshtein.distance(a, b) / longest


@lru_cache(maxsize=1)
def _model():
    from sentence_transformers import SentenceTransformer  # slow import, load lazily
    return SentenceTransformer(MODEL_NAME)


def cosine_sim(a, b):
    """Cosine similarity of normalized sentence embeddings (dot product)."""
    va, vb = _model().encode([a, b], normalize_embeddings=True)
    return float(va @ vb)


def cosine_dist(a, b):
    return 1 - cosine_sim(a, b)


def scores(a, b):
    cs = cosine_sim(a, b)
    return {
        "levenshtein_sim": round(levenshtein_sim(a, b), 4),
        "cosine_sim": round(cs, 4),
        "cosine_dist": round(1 - cs, 4),
    }


ORIG = "Dr. Cohen did not approve the budget for 2025, because the report arrived late."
R1 = "Dr. Cohen did not approve the 2025 budget because the report came late."
R3 = "Dr. Kahn approved the budget for 2025, although the report arrived late."


def demo():
    pairs = [("ORIG vs R1", ORIG, R1), ("ORIG vs R3", ORIG, R3), ("R1 vs R3", R1, R3)]
    print(f"{'pair':<12} {'levenshtein_sim':>16} {'cosine_sim':>11} {'cosine_dist':>12}")
    for name, a, b in pairs:
        s = scores(a, b)
        print(f"{name:<12} {s['levenshtein_sim']:>16.4f} {s['cosine_sim']:>11.4f} "
              f"{s['cosine_dist']:>12.4f}")


def main():
    p = argparse.ArgumentParser(description="Levenshtein and embedding similarity of two files.")
    p.add_argument("file_a", nargs="?")
    p.add_argument("file_b", nargs="?")
    p.add_argument("--demo", action="store_true", help="run the built-in test pairs")
    a = p.parse_args()
    if a.demo:
        return demo()
    if not (a.file_a and a.file_b):
        p.error("FILE_A and FILE_B are required (or use --demo)")
    texts = []
    for path in (a.file_a, a.file_b):
        with open(path, encoding="utf-8") as f:
            texts.append(f.read().strip())
    print(json.dumps(scores(*texts), indent=2))


if __name__ == "__main__":
    main()
