"""Text noise generators: character-level and word-level (stdlib only).

Usage:
    uv run noise.py FILE --type char|word --level 0.2 --seed 42
    uv run noise.py FILE --demo        # char 20/40 %, word 20/40 %
"""
import argparse
import random
import re
import string

# QWERTY neighbours of each letter.
_ROWS = ["qwertyuiop", "asdfghjkl", "zxcvbnm"]
NEIGHBOURS = {}
for r, row in enumerate(_ROWS):
    for c, ch in enumerate(row):
        near = set()
        if c > 0:
            near.add(row[c - 1])
        if c < len(row) - 1:
            near.add(row[c + 1])
        for dr in (-1, 1):
            if 0 <= r + dr < len(_ROWS):
                other = _ROWS[r + dr]
                near.update(other[i] for i in (c - 1, c, c + 1) if 0 <= i < len(other))
        NEIGHBOURS[ch] = sorted(near)

WORDS = """banana spaceship violin umbrella glacier pickle thunder lantern
walrus cactus marble trumpet volcano pajamas compass dolphin turnip
saxophone igloo mustard pyramid kettle tornado biscuit helmet jungle
oyster pendulum scooter anchor zebra mitten cobweb harvest""".split()

_ASCII = set(string.ascii_letters)


def _same_case(new, old):
    """Give `new` the capitalisation style of `old`."""
    if old.isupper() and len(old) > 1:
        return new.upper()
    if old[:1].isupper():
        return new.capitalize()
    return new


def char_noise(text, level, seed):
    """Corrupt a fraction `level` of the letters (typo, deletion or swap)."""
    rng = random.Random(seed)
    chars = list(text)
    letters = [i for i, ch in enumerate(chars) if ch in _ASCII]
    chosen = sorted(rng.sample(letters, round(level * len(letters))))
    skip = set()
    for i in chosen:
        if i in skip:  # already consumed by a previous swap
            continue
        op = rng.choice(["replace", "delete", "swap"])
        nxt_ok = i + 1 < len(chars) and chars[i + 1] in _ASCII and i + 1 not in chosen
        if op == "swap" and not nxt_ok:
            op = "replace"
        if op == "replace":
            old = chars[i]
            chars[i] = _same_case(rng.choice(NEIGHBOURS[old.lower()]), old)
        elif op == "delete":
            chars[i] = ""
        else:
            chars[i], chars[i + 1] = chars[i + 1], chars[i]
            skip.add(i + 1)
    return "".join(chars)


def word_noise(text, level, seed):
    """Replace a fraction `level` of the words with unrelated English words."""
    rng = random.Random(seed)
    pattern = re.compile(r"[A-Za-z]+(?:'[A-Za-z]+)*")
    matches = list(pattern.finditer(text))
    chosen = set(rng.sample(range(len(matches)), round(level * len(matches))))
    out, pos = [], 0
    for idx, m in enumerate(matches):
        out.append(text[pos:m.start()])
        word = m.group()
        if idx in chosen:
            word = _same_case(rng.choice([w for w in WORDS if w != word.lower()]), word)
        out.append(word)
        pos = m.end()
    out.append(text[pos:])
    return "".join(out)


def apply(kind, text, level, seed):
    return (char_noise if kind == "char" else word_noise)(text, level, seed)


def main():
    p = argparse.ArgumentParser(description="Add character or word noise to a text file.")
    p.add_argument("file")
    p.add_argument("--type", choices=["char", "word"], default="char")
    p.add_argument("--level", type=float, default=0.2, help="fraction 0..1")
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--demo", action="store_true", help="char 20/40 %%, word 20/40 %%")
    a = p.parse_args()
    if not 0 <= a.level <= 1:
        p.error("--level must be between 0 and 1")
    with open(a.file, encoding="utf-8") as f:
        text = f.read().strip()
    runs = ([("char", 0.2), ("char", 0.4), ("word", 0.2), ("word", 0.4)]
            if a.demo else [(a.type, a.level)])
    for kind, level in runs:
        if a.demo:
            print(f"--- {kind} {level:.0%} (seed {a.seed}) ---")
        print(apply(kind, text, level, a.seed))
        if a.demo:
            print()


if __name__ == "__main__":
    main()
