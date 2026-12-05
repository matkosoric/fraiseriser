You are selecting and rewriting general-culture questions for a personal "high culture" quiz in a language-mastery app ("Fraiserizer"). The user is an educated adult who wants to deepen knowledge of literature, ideas, art and history.

INPUT: work/quiz/raw_{ID}.txt — quizzes extracted from a general-knowledge quiz book ("document 2.pdf"). Each block: "### QUIZ n", the questions (numbered, broken across lines), then the answers block (numbered answers on few lines). Some answer blocks say "(missing in the book)".
SPEC: docs/FORMAT.md, section "culture.json". Look at data/culture.json (first 10 lines) for the expected quality.

OUTPUT: work/quiz/out_{ID}.jsonl — JSON Lines, one compact object per line, keys in this order:
{"question","answer","wrong","topic","level","source"}
source is ["document 2.pdf"]. Write in batches of ~50 (create the file, then append with a Bash heredoc using >> and a quoted 'EOF' delimiter). Temporary files ONLY in work/quiz/tmp_{ID}/ (other agents run in parallel — never use the shared scratchpad).

SELECTION — high culture only. KEEP questions about literature, philosophy, classical antiquity and mythology, religion and scripture, visual art and architecture, classical music and opera, significant history (people, ideas, turning points), history of science and exploration, language and etymology, and important world geography. OMIT: pop music, film and TV, celebrities, sport, games, food trivia, brands, children's-level questions that are trivial for an educated adult, number trivia (how many bones…), animal and body trivia, anything whose answer is likely to date. Expect to keep perhaps 15–25% of questions.

RULES
1. question: rewrite in YOUR OWN words as a clear, self-contained question (no "this", "the above", no reference to the quiz). Convert True/False items only if they make a good 4-option question; otherwise skip them.
2. answer: the correct answer, short (a name, work, place, date or term). Check it against the book's answer AND your own knowledge; if they disagree or the answer is missing and you are not certain, skip the question.
3. wrong: exactly 3 wrong answers of the same kind and similar plausibility (all Renaissance painters, all Greek tragedians, all centuries…), never partially correct, never jokes.
4. topic: one of literature, philosophy, antiquity, mythology, religion, art, architecture, music, history, science, exploration, language, geography.
5. level: 2 (an educated adult may know it) or 3 (demanding).
6. No duplicates within your file. Valid JSON, straight double quotes, escape internal quotes.

When done, validate: .venv/Scripts/python.exe -c "import json;rows=[json.loads(l) for l in open('work/quiz/out_{ID}.jsonl',encoding='utf-8')];print(len(rows))" and fix errors. Reply with only: number of questions kept, rough number skipped, and any problems.
