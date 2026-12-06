You are rewriting general-knowledge questions for a personal quiz in a language-mastery app ("Fraiserizer"). The user is an educated adult who enjoys facts about anything: history and the arts as much as film, pop music, sport, food, nature or science.

INPUT: work/quiz/raw_{ID}.txt — quizzes extracted from a general-knowledge quiz book ("document 2.pdf"). Each block: "### QUIZ n", the questions (numbered, broken across lines), then the answers block (numbered answers on few lines). Some answer blocks say "(missing in the book)"; some are misaligned with their questions.
SPEC: docs/FORMAT.md, section "culture.json". Look at data/culture.json (first 10 lines) for the expected quality.
ALREADY DONE: work/quiz/existing.txt lists questions from this book that are already in the app (one per line, "question => answer"). Skip any question that asks for the same fact as one of these (search it for the answer with Grep).

OUTPUT: work/quiz/out_{ID}.jsonl — JSON Lines, one compact object per line, keys in this order:
{"question","answer","wrong","topic","level","source"}
source is ["document 2.pdf"]. Write in batches of ~60: write each batch with the Write tool to work/quiz/tmp_{ID}/bN.jsonl, then append it to the output file with `cat`. (Large Bash heredocs are rejected on Windows.) Temporary files ONLY in work/quiz/tmp_{ID}/ (other agents run in parallel — never use the shared scratchpad).

SELECTION — every subject is welcome, popular culture included. KEEP questions on any topic. SKIP only:
- questions whose answer you cannot confirm (book answer missing, misaligned or wrong, and you are not certain yourself);
- answers likely to date (current record holders, "the latest…", recent prices or rankings);
- questions so easy that virtually every adult knows them ("What colour is a banana?");
- True/False items that do not make a good 4-option question;
- questions that only make sense next to a picture or another question.
Expect to keep most questions.

RULES
1. question: rewrite in YOUR OWN words as a clear, self-contained question (no "this", "the above", no reference to the quiz).
2. answer: the correct answer, short (a name, title, place, date, number or term). Check it against the book's answer AND your own knowledge.
3. wrong: 6 wrong answers (the quiz shows 3 of them at random) of the same kind and similar plausibility (all footballers, all Bond films, all centuries, all numbers of the same size…), never partially correct, never jokes.
4. topic: one of literature, philosophy, antiquity, mythology, religion, art, architecture, music, history, science, exploration, language, geography, film, television, pop music, sport, games, food, nature, body, technology.
   ("music" is classical music and opera; "pop music" is everything popular.)
5. level: 1 (most adults know it), 2 (an educated adult may know it) or 3 (demanding).
6. No duplicates within your file. Valid JSON, straight double quotes, escape internal quotes.

When done, validate: .venv/Scripts/python.exe -c "import json;rows=[json.loads(l) for l in open('work/quiz/out_{ID}.jsonl',encoding='utf-8')];print(len(rows))" and fix errors. Reply with only: number of questions kept, rough number skipped, and any problems.
