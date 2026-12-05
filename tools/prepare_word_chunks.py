"""Turn the raw PDF extraction (dictionary.txt) into deduplicated JSONL chunks.

Each chunk line is one headword with every raw hint the PDFs gave for it:
    {"word": "abase", "hints": [{"source": "SAT1000", "pos": "v.", "text": "..."}, ...]}

The chunks are then rewritten into the standard Fraiserizer word format
(see docs/FORMAT.md) and merged with tools/merge_words.py.

Usage:
    python tools/prepare_word_chunks.py [dictionary.txt] [work/words] [pilot_size] [chunks]
"""
import json
import re
import sys
from pathlib import Path

SAT_POS = re.compile(r"^(?P<word>[^:(]+?)\s*\((?P<pos>[a-z. /,]+)\)\s*:\s*(?P<text>.*)$")
PLAIN = re.compile(r"^(?P<word>[^:]+?)\s*:\s*(?P<text>.*)$")
BARRON_PREFIX = re.compile(r"^Barron GRE word list - [A-Z]\s+")
LETTER_TAIL = re.compile(r"\s*A B C D E F G H I J K L M N O P Q R S T U V W X Y Z(\s+TOP)?\s*$")


def clean(text: str) -> str:
    text = BARRON_PREFIX.sub("", text)
    text = LETTER_TAIL.sub("", text)
    return re.sub(r"\s+", " ", text).strip()


def parse(path: Path) -> dict:
    entries: dict[str, dict] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        m = SAT_POS.match(line)
        if m:
            source, pos = "SAT1000", m["pos"].strip()
        else:
            m = PLAIN.match(line)
            if not m:
                continue
            source, pos = "GRE3500", None
        word = m["word"].strip()
        key = word.lower()
        entry = entries.setdefault(key, {"word": word, "hints": []})
        entry["hints"].append({"source": source, "pos": pos, "text": clean(m["text"])})
    return entries


def main() -> None:
    src = Path(sys.argv[1] if len(sys.argv) > 1 else "dictionary.txt")
    out = Path(sys.argv[2] if len(sys.argv) > 2 else "work/words")
    pilot = int(sys.argv[3]) if len(sys.argv) > 3 else 80
    chunks = int(sys.argv[4]) if len(sys.argv) > 4 else 11
    out.mkdir(parents=True, exist_ok=True)

    entries = sorted(parse(src).values(), key=lambda e: e["word"].lower())
    groups = {"raw_pilot": entries[:pilot]}
    rest = entries[pilot:]
    size = -(-len(rest) // chunks)
    for i in range(chunks):
        groups[f"raw_{i:02d}"] = rest[i * size:(i + 1) * size]

    for name, group in groups.items():
        with open(out / f"{name}.jsonl", "w", encoding="utf-8") as f:
            for e in group:
                f.write(json.dumps(e, ensure_ascii=False) + "\n")
        print(f"{name}: {len(group)} entries")
    print(f"total unique headwords: {len(entries)}")


if __name__ == "__main__":
    main()
