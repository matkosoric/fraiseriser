"""Add extra wrong answers to general-knowledge questions in data/culture.json.

Reads every <work_dir>/out_*.jsonl, one {"q": question, "extra": [...]} per line,
and appends the extras to the matching question's `wrong` list (up to 6 in all),
skipping any that repeat the answer or an existing wrong answer. The app shows 3
of the wrong answers at random each time a question is asked.

Usage:
    python tools/add_wrong_answers.py work/wrong
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from merge_entries import plain  # noqa: E402

MAX_WRONG = 6


def main() -> int:
    work = Path(sys.argv[1] if len(sys.argv) > 1 else "work/wrong")
    target = Path(__file__).parent.parent / "data" / "culture.json"
    rows = json.loads(target.read_text(encoding="utf-8"))
    by_q = {r["question"]: r for r in rows}

    added = unmatched = skipped = 0
    for path in sorted(work.glob("out_*.jsonl")):
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            rec = json.loads(line)
            row = by_q.get(rec.get("q"))
            if row is None:
                unmatched += 1
                continue
            taken = {plain(row["answer"])} | {plain(w) for w in row["wrong"]}
            for w in rec.get("extra", []):
                w = w.strip() if isinstance(w, str) else ""
                if not w or plain(w) in taken or len(row["wrong"]) >= MAX_WRONG:
                    skipped += 1
                    continue
                row["wrong"].append(w)
                taken.add(plain(w))
                added += 1

    target.write_text("[\n" + ",\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n]\n", encoding="utf-8")
    full = sum(len(r["wrong"]) >= MAX_WRONG for r in rows)
    print(f"{target}: {added} wrong answers added, {skipped} skipped (repeats or over {MAX_WRONG}), "
          f"{unmatched} lines matched no question; {full} of {len(rows)} questions now have {MAX_WRONG}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
