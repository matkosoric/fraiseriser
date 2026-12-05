"""Pair each quiz's questions with its answers from the back of a quiz book.

Reads <dir>/pages.txt (from extract_pdf_text.py) and writes <dir>/quizzes.jsonl:
    {"quiz": 12, "questions": "...", "answers": "..."}

Usage:
    python tools/split_quiz.py work/quiz [first_answer_page]
"""
import json
import re
import sys
from pathlib import Path

# "QUIZ 12", but not the range header "QUIZ 1–8" at the top of answer pages.
HEADER = re.compile(r"QUIZ\s*(\d+)(?!\d)(?!\s*[–—�-]\s*\d)")


def split(text: str) -> dict[int, str]:
    parts: dict[int, str] = {}
    matches = list(HEADER.finditer(text))
    for m, nxt in zip(matches, matches[1:] + [None]):
        body = text[m.end(): nxt.start() if nxt else len(text)]
        n = int(m[1])
        parts[n] = parts.get(n, "") + body
    return parts


def main() -> None:
    d = Path(sys.argv[1])
    first_answer_page = int(sys.argv[2]) if len(sys.argv) > 2 else None
    pages = re.split(r"=== page (\d+) ===\n", (d / "pages.txt").read_text(encoding="utf-8"))[1:]
    pages = [(int(pages[i]), pages[i + 1]) for i in range(0, len(pages), 2)]
    if first_answer_page is None:
        first_answer_page = next(n for n, t in pages if re.search(r"^\d*\s*\|?\s*Answers", t, re.M | re.I))
    q_text = "\n".join(t for n, t in pages if n < first_answer_page)
    a_text = "\n".join(t for n, t in pages if n >= first_answer_page)
    questions, answers = split(q_text), split(a_text)
    with open(d / "quizzes.jsonl", "w", encoding="utf-8") as f:
        for n in sorted(questions):
            f.write(json.dumps({"quiz": n, "questions": questions[n].strip(),
                                "answers": answers.get(n, "").strip()}, ensure_ascii=False) + "\n")
    missing = [n for n in questions if n not in answers]
    print(f"answers start p{first_answer_page}; {len(questions)} quizzes, {len(missing)} without answers {missing[:10]}")


if __name__ == "__main__":
    main()
