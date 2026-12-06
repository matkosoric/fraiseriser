"""Validate rewritten word entries and merge them into data/words.json.

Reads every work/words/out_*.jsonl (the rewritten entries, see docs/FORMAT.md),
merges them with what data/words.json already holds, and rewrites the file
sorted by headword, one entry per line. Problems are printed; entries that
cannot be used in the quiz are skipped. The same works for the Croatian
vocabulary: give data/croatian.json as the target (Croatian rules then apply).

Usage:
    python tools/merge_words.py [work/words] [data/words.json]
    python tools/merge_words.py work/hr data/croatian.json
"""
import json
import re
import sys
from pathlib import Path

POS = {"noun", "verb", "adjective", "adverb"}
KEYS = ["word", "pos", "definition", "example", "synonyms", "decoys", "origin", "level", "source"]
LANG = "en"  # "hr" when merging into data/croatian.json


def family_stem(word: str) -> str:
    w = word.lower()
    return w[: max(4, len(w) - 3)] if len(w) > 4 else w


def check(e: dict) -> list[str]:
    problems = []
    if not e.get("word") or not isinstance(e["word"], str):
        return ["missing word"]
    if e["word"].strip().endswith("-") or e["word"].strip().startswith("-"):
        return ["missing word: affix, not a word"]
    if e.get("pos") not in POS:
        problems.append(f"bad pos {e.get('pos')!r}")
    d = e.get("definition") or ""
    if len(d) < 6:
        problems.append("definition missing or too short")
    stem = family_stem(e["word"])
    if re.search(r"\b" + re.escape(stem), d.lower()):
        problems.append(f"definition contains word family ({stem}…)")
    if LANG == "en" and e.get("pos") == "verb" and d and not d.lower().startswith("to "):
        problems.append("verb definition does not start with 'to'")
    if LANG == "hr" and e.get("pos") == "verb" and d and not is_hr_infinitive_phrase(d):
        problems.append("verb definition has no infinitive")
    return problems


def is_hr_infinitive_phrase(d: str) -> bool:
    """A Croatian verb definition should contain an infinitive early on ("javno se odreći …")."""
    return any(re.search(r"(ti|ći)$", w) for w in re.findall(r"[^\W\d_]+", d.lower())[:8])


LATEX_ACCENTS = {"'": "\u0301", "`": "\u0300", "^": "\u0302", '"': "\u0308", "~": "\u0303", "c": "\u0327"}


def clean_headword(word: str) -> str:
    """Undo PDF-extraction junk: 'facade(fa\\c{c}ade)' -> 'façade', 'expos\\'e' -> 'exposé', 'stem_from' -> 'stem from'."""
    import unicodedata
    word = word.strip().replace("_", " ")
    m = re.fullmatch(r"[^()]+\((.+)\)", word)
    if m and "\\" in m[1]:
        word = m[1]
    word = re.sub(r"\\([`'^\"~c])\{?([A-Za-z])\}?", lambda x: x[2] + LATEX_ACCENTS[x[1]], word)
    word = unicodedata.normalize("NFC", word)
    return SPELLING_FIXES.get(word, word)


# Typos in the source PDFs and accents the rewrite dropped.
SPELLING_FIXES = {"mutablility": "mutability", "matinee": "matinée", "naivete": "naïveté", "facade": "façade", "avantgarde": "avant-garde"}


def normalise(e: dict) -> dict:
    word = clean_headword(e["word"])
    lw = word.lower()
    syn = [s.strip() for s in e.get("synonyms") or [] if s and s.strip().lower() != lw]
    syn_l = {s.lower() for s in syn}
    dec = [s.strip() for s in e.get("decoys") or [] if s and s.strip().lower() not in syn_l | {lw}]
    level = e.get("level") if e.get("level") in (1, 2, 3) else 2
    src = e.get("source") or []
    out = {
        "word": word,
        "pos": e["pos"],
        "definition": e["definition"].strip().rstrip("."),
        "example": (e.get("example") or "").strip(),
        "synonyms": list(dict.fromkeys(syn)),
        "decoys": list(dict.fromkeys(dec)),
        "level": level,
        "source": sorted(set(src if isinstance(src, list) else [src])),
    }
    if not out["example"]:
        del out["example"]
    if (e.get("origin") or "").strip():
        out["origin"] = e["origin"].strip()
    return out


def main() -> None:
    work = Path(sys.argv[1] if len(sys.argv) > 1 else "work/words")
    target = Path(sys.argv[2] if len(sys.argv) > 2 else "data/words.json")
    global LANG
    LANG = "hr" if target.name.startswith("croatian") else "en"

    merged: dict[tuple, dict] = {}
    if target.exists():
        for e in json.loads(target.read_text(encoding="utf-8")):
            merged[(e["word"].lower(), e["pos"], e["definition"].lower())] = e

    skipped = warned = 0
    for path in sorted(work.glob("out_*.jsonl")):
        for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if not line.strip():
                continue
            try:
                e = json.loads(line)
            except json.JSONDecodeError as err:
                print(f"{path.name}:{n}: bad JSON ({err})")
                skipped += 1
                continue
            problems = check(e)
            fatal = [p for p in problems if p.startswith(("missing", "bad pos", "definition missing"))]
            if problems:
                print(f"{path.name}:{n}: {e.get('word')}: {'; '.join(problems)}")
                warned += 1
            if fatal:
                skipped += 1
                continue
            e = normalise(e)
            key = (e["word"].lower(), e["pos"], e["definition"].lower())
            if key in merged:
                old = merged[key]
                old["source"] = sorted(set(old["source"]) | set(e["source"]))
            else:
                merged[key] = e

    rows = sorted(merged.values(), key=lambda e: (e["word"].lower(), e["pos"]))
    target.parent.mkdir(parents=True, exist_ok=True)
    with open(target, "w", encoding="utf-8") as f:
        f.write("[\n")
        f.write(",\n".join(json.dumps({k: e[k] for k in KEYS if k in e}, ensure_ascii=False) for e in rows))
        f.write("\n]\n")

    by_pos = {}
    for e in rows:
        by_pos[e["pos"]] = by_pos.get(e["pos"], 0) + 1
    print(f"wrote {len(rows)} entries to {target} {by_pos}; warnings {warned}, skipped {skipped}")


if __name__ == "__main__":
    main()
