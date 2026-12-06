"""Check every file in data/ against docs/FORMAT.md before committing.

Errors are problems that break or spoil a question (missing fields, duplicates,
a Latin situation that quotes its own phrase, a quiz answer repeated among the
wrong answers…). Warnings are worth a look but may be fine.
Exits with status 1 if there is any error.

Usage:
    python tools/check_data.py [--all]     (--all lists every warning, not just the first few)
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from merge_entries import key_for, plain  # noqa: E402
from merge_words import family_stem, is_hr_infinitive_phrase  # noqa: E402

POS = {"noun", "verb", "adjective", "adverb"}
LANGS = {"la", "fr", "el", "de", "it", "es"}
TOPICS = {"literature", "philosophy", "antiquity", "mythology", "religion", "art", "architecture",
          "music", "history", "science", "exploration", "language", "geography",
          "film", "television", "pop music", "sport", "games", "food", "nature", "body", "technology"}
# Definitions flagged by the word-family check that were reviewed and are fine
# ("ballast … balloon", "mat … material").
REVIEWED_FAMILY = {"array", "ballast", "breach", "entrée", "facet", "lineage", "mat", "memorial",
                   "oversee", "shard", "shrivel", "traverse", "tremor"}
# Mirrors isVerbPhrase in web/app.js.
VERB_PHRASE = re.compile(r"^(not |never )?to (?!(the|a|an|my|one's|his|her|its|their|our|your|this|that|all|"
                         r"some|no|good|best|date|boot|wit|hand)\b)", re.I)


class Report:
    def __init__(self, name: str):
        self.name, self.errors, self.warnings = name, [], []

    def error(self, msg: str):
        self.errors.append(msg)

    def warn(self, msg: str):
        self.warnings.append(msg)


def load(path: Path, rep: Report) -> list:
    try:
        rows = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as err:
        rep.error(f"cannot read: {err}")
        return []
    if not isinstance(rows, list):
        rep.error("not a JSON array")
        return []
    for i, e in enumerate(rows):
        if not e.get("source"):
            rep.warn(f"#{i} has no source")
    return rows


def check_words(rows: list, rep: Report, lang: str = "en") -> None:
    seen = set()
    for e in rows:
        w = e.get("word", "")
        tag = f"{w!r}"
        if e.get("pos") not in POS:
            rep.error(f"{tag}: bad pos {e.get('pos')!r}")
        d = e.get("definition") or ""
        if len(d) < 6:
            rep.error(f"{tag}: definition missing or too short")
        key = (w.lower(), e.get("pos"), d.lower())
        if key in seen:
            rep.error(f"{tag}: duplicate entry")
        seen.add(key)
        if lang == "en" and e.get("pos") == "verb" and d and not d.lower().startswith("to "):
            rep.error(f"{tag}: verb definition does not start with 'to'")
        if lang == "hr" and e.get("pos") == "verb" and d and not is_hr_infinitive_phrase(d):
            rep.warn(f"{tag}: verb definition has no infinitive: {d!r}")
        syn = {s.lower() for s in e.get("synonyms", [])}
        dec = {s.lower() for s in e.get("decoys", [])}
        if w.lower() in syn | dec:
            rep.error(f"{tag}: lists itself as a synonym or decoy")
        if syn & dec:
            rep.error(f"{tag}: decoy is also a synonym: {sorted(syn & dec)}")
        if w not in REVIEWED_FAMILY and re.search(r"\b" + re.escape(family_stem(w)), d.lower()):
            rep.warn(f"{tag}: definition may give the word away: {d!r}")
    by_pos = Counter(e.get("pos") for e in rows)
    for pos, n in by_pos.items():
        if n < 30:
            rep.warn(f"only {n} {pos}s: some {pos} questions get fewer than 4 answers")


def check_phrases(rows: list, rep: Report) -> None:
    seen = {}
    for e in rows:
        p = e.get("phrase", "")
        if not p or not e.get("meaning"):
            rep.error(f"{p!r}: missing phrase or meaning")
            continue
        k = key_for("phrases", e)
        if k in seen:
            rep.error(f"{p!r}: duplicate of {seen[k]!r}")
        seen[k] = p
        if VERB_PHRASE.match(p) and not e["meaning"].lower().startswith("to "):
            rep.warn(f"{p!r}: verb idiom whose meaning does not start with 'to'")
        if plain(p) in {plain(d) for d in e.get("decoys", [])}:
            rep.error(f"{p!r}: lists itself as a decoy")


def check_foreign(rows: list, rep: Report) -> None:
    seen = {}
    for e in rows:
        p = e.get("phrase", "")
        missing = [f for f in ("phrase", "lang", "meaning", "situation") if not e.get(f)]
        if missing:
            rep.error(f"{p!r}: missing {', '.join(missing)}")
            continue
        if e["lang"] not in LANGS:
            rep.error(f"{p!r}: unknown lang {e['lang']!r}")
        if len(plain(p)) > 3 and plain(p) in plain(e["situation"]):
            rep.error(f"{p!r}: situation quotes the phrase")
        k = key_for("foreign", e)
        if k in seen:
            rep.error(f"{p!r}: duplicate of {seen[k]!r}")
        seen[k] = p
        if plain(p) in {plain(d) for d in e.get("decoys", [])}:
            rep.error(f"{p!r}: lists itself as a decoy")
    for lang, n in Counter(e.get("lang") for e in rows).items():
        if n < 4:
            rep.warn(f"only {n} '{lang}' phrases: their wrong answers come from other languages")


def check_culture(rows: list, rep: Report) -> None:
    seen = {}
    for e in rows:
        q = (e.get("question") or "")[:60]
        if not e.get("question") or not e.get("answer"):
            rep.error(f"{q!r}: missing question or answer")
            continue
        wrong = e.get("wrong") or []
        if not 3 <= len(wrong) <= 6 or len({plain(w) for w in wrong}) != len(wrong):
            rep.error(f"{q!r}: needs 3 to 6 distinct wrong answers")
        elif len(wrong) == 3:
            rep.warn(f"{q!r}: only 3 wrong answers, so the same ones come back every time")
        if plain(e["answer"]) in {plain(w) for w in wrong}:
            rep.error(f"{q!r}: answer repeated among the wrong answers")
        if e.get("topic") not in TOPICS:
            rep.warn(f"{q!r}: unusual topic {e.get('topic')!r}")
        k = key_for("culture", e)
        if k in seen:
            rep.error(f"{q!r}: duplicate question")
        seen[k] = q


def main() -> int:
    show_all = "--all" in sys.argv
    data = Path(__file__).parent.parent / "data"
    checks = {"words": check_words, "croatian": lambda rows, rep: check_words(rows, rep, "hr"),
              "phrases": check_phrases, "foreign": check_foreign, "culture": check_culture}
    total_errors = 0
    for name, check in checks.items():
        rep = Report(name)
        path = data / f"{name}.json"
        rows = load(path, rep) if path.exists() else []
        if path.exists():
            check(rows, rep)
        total_errors += len(rep.errors)
        status = "FAIL" if rep.errors else "ok"
        print(f"{name + '.json':14} {len(rows):6} entries  {status:4}  {len(rep.errors)} errors, {len(rep.warnings)} warnings")
        for msg in rep.errors:
            print(f"    error: {msg}")
        for msg in rep.warnings if show_all else rep.warnings[:5]:
            print(f"    warning: {msg}")
        if not show_all and len(rep.warnings) > 5:
            print(f"    … {len(rep.warnings) - 5} more warnings (use --all)")
    return 1 if total_errors else 0


if __name__ == "__main__":
    sys.exit(main())
