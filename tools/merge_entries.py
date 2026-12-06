"""Validate rewritten phrase / foreign / culture entries and merge them into data/.

Reads every <work_dir>/out_*.jsonl, checks each entry against docs/FORMAT.md,
merges duplicates (with each other and with what the data file already holds:
sources are combined, missing optional fields filled in) and rewrites the data
file sorted, one entry per line.

Usage:
    python tools/merge_entries.py phrases work/idioms
    python tools/merge_entries.py foreign work/latin
    python tools/merge_entries.py culture work/quiz
"""
import json
import re
import sys
import unicodedata
from pathlib import Path

KEYS = {
    "phrases": ["phrase", "meaning", "example", "origin", "decoys", "level", "source"],
    "foreign": ["phrase", "lang", "literal", "meaning", "situation", "origin", "decoys", "kind", "level", "source"],
    "culture": ["question", "answer", "wrong", "topic", "level", "source"],
}
REQUIRED = {
    "phrases": ["phrase", "meaning"],
    "foreign": ["phrase", "lang", "meaning", "situation"],
    "culture": ["question", "answer", "wrong"],
}


TOPIC_ALIASES = {"classical antiquity": "antiquity", "etymology": "language", "history of ideas": "philosophy",
                 "opera": "music", "literature and language": "literature",
                 "popular music": "pop music", "pop": "pop music", "tv": "television", "cinema": "film",
                 "food and drink": "food", "food & drink": "food", "human body": "body", "natural world": "nature",
                 "animals": "nature", "sports": "sport", "classical music": "music"}


def plain(text: str) -> str:
    text = unicodedata.normalize("NFKD", text or "")
    text = "".join(c for c in text if not unicodedata.combining(c)).lower()
    return re.sub(r"[^a-z0-9' ]+", " ", text).strip()


def key_for(kind: str, e: dict) -> str:
    if kind == "phrases":
        p = plain(e["phrase"]).replace("someone's", "one's").replace("your ", "one's ")
        p = re.sub(r"^(to|a|an|the) ", "", p)
        p = re.sub(r"\b(someone|somebody|something|sth|sb)\b", "x", p)
        return re.sub(r"\s+", " ", p)
    if kind == "foreign":
        return re.sub(r"\s+", " ", plain(e["phrase"]))
    words = sorted(set(w for w in plain(e["question"]).split() if len(w) > 3))
    return plain(e["answer"]) + "|" + " ".join(words[:8])


def problems(kind: str, e: dict) -> list[str]:
    out = [f"missing {f}" for f in REQUIRED[kind] if not e.get(f)]
    if out:
        return out
    if kind == "foreign":
        head = plain(e["phrase"])
        if len(head) > 3 and head in plain(e["situation"]):
            out.append("situation quotes the phrase")
    if kind == "culture":
        wrong = [w for w in e["wrong"] if isinstance(w, str) and w.strip()]
        if not 3 <= len(wrong) <= 6 or len({plain(w) for w in wrong}) != len(wrong):
            out.append("needs 3 to 6 distinct wrong answers")
        if plain(e["answer"]) in {plain(w) for w in wrong}:
            out.append("answer repeated among wrong answers")
    return out


def tidy(kind: str, e: dict) -> dict:
    out = {}
    for k in KEYS[kind]:
        v = e.get(k)
        if v in (None, "", []):
            continue
        if isinstance(v, str):
            v = v.strip()
        out[k] = v
    if "level" in KEYS[kind]:
        out["level"] = out.get("level") if out.get("level") in (1, 2, 3) else 2
    src = out.get("source") or []
    out["source"] = sorted(set(src if isinstance(src, list) else [src]))
    if kind == "culture" and out.get("topic"):
        out["topic"] = TOPIC_ALIASES.get(out["topic"].lower(), out["topic"].lower())
    if "decoys" in out:
        own = plain(out["phrase"])
        out["decoys"] = list(dict.fromkeys(d.strip() for d in out["decoys"] if d and plain(d) != own))
    return out


def merge_into(old: dict, new: dict) -> None:
    old["source"] = sorted(set(old.get("source", [])) | set(new.get("source", [])))
    for k, v in new.items():
        if k not in old:
            old[k] = v


def main() -> None:
    kind, work = sys.argv[1], Path(sys.argv[2])
    target = Path(f"data/{kind}.json")
    merged: dict[str, dict] = {}
    if target.exists():
        for e in json.loads(target.read_text(encoding="utf-8")):
            e = tidy(kind, e)
            merged.setdefault(key_for(kind, e), e)

    added = dupes = rejected = 0
    for path in sorted(work.glob("out_*.jsonl")):
        for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if not line.strip():
                continue
            try:
                e = json.loads(line)
            except json.JSONDecodeError as err:
                print(f"{path.name}:{n}: bad JSON ({err})")
                rejected += 1
                continue
            bad = problems(kind, e)
            if bad:
                print(f"{path.name}:{n}: {'; '.join(bad)}: {str(e.get('phrase') or e.get('question'))[:60]}")
                rejected += 1
                continue
            e = tidy(kind, e)
            k = key_for(kind, e)
            if k in merged:
                merge_into(merged[k], e)
                dupes += 1
            else:
                merged[k] = e
                added += 1

    sort_key = (lambda e: plain(e.get("phrase") or e.get("question")))
    rows = sorted(merged.values(), key=sort_key)
    with open(target, "w", encoding="utf-8") as f:
        f.write("[\n" + ",\n".join(json.dumps({k: e[k] for k in KEYS[kind] if k in e}, ensure_ascii=False)
                                     for e in rows) + "\n]\n")
    print(f"{target}: {len(rows)} entries ({added} new, {dupes} merged duplicates, {rejected} rejected)")


if __name__ == "__main__":
    main()
