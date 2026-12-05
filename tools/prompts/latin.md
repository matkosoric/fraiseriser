You are building Latin phrase entries for a personal language-mastery quiz app ("Fraiserizer"). The user is an advanced speaker who wants to master Latin phrases used in English writing and recognise when each applies.

INPUT: work/latin/raw_{ID}.txt — text extracted from a dictionary of Latin phrases used in English ("document 4.pdf"). Each entry: the Latin phrase, a marker (^ or ~), translation/meaning, often the source author and work, sometimes dated English quotations. Extraction is noisy (odd spacing, running heads in capitals, page furniture).
SPEC: docs/FORMAT.md, section "foreign.json". Follow it. Look at data/foreign.json (first 10 lines) for the expected quality.

OUTPUT: work/latin/out_{ID}.jsonl — JSON Lines, one compact object per line, keys in this order:
{"phrase","lang","literal","meaning","situation","origin","decoys","kind","level","source"}   ("origin" may be omitted)
lang is "la" (if an entry is actually Greek or another language, use its code). source is ["document 4.pdf"].
Write in batches of ~40 entries (create the file, then append with a Bash heredoc using >> and a quoted 'EOF' delimiter). Temporary files ONLY in work/latin/tmp_{ID}/ (other agents run in parallel — never use the shared scratchpad).

SELECTION: KEEP phrases with real currency in English (legal, scholarly, ecclesiastical, logical, medical, mottoes) and famous quotations that are used allusively (timeo Danaos et dona ferentes, quis custodiet ipsos custodes). OMIT: everyday abbreviations and trivial phrases every speaker knows (etc., et cetera, per cent, vice versa, a.m./p.m., per capita, versus, via), obscure quotations nobody uses in English, near-duplicate variants (merge them), and cross-reference stubs.

RULES
1. phrase: the standard Latin form as used in English, lower case except proper nouns; no abbreviation dots unless standard.
2. literal: word-for-word translation. meaning: what it means when used in English, in YOUR OWN words, max ~20 words.
3. situation: a concrete 1–2 sentence scenario where the phrase is the apt comment. It must NOT contain the phrase or its translation, and must be specific enough that it fits this phrase better than its near neighbours.
4. origin: optional; author and work (e.g. "Juvenal, Satires VI") or one short sentence of history, in your own words.
5. decoys: 3–4 OTHER real Latin phrases used in English that a learner could confuse with it (similar form or neighbouring meaning: a fortiori / a priori / a posteriori; sub judice / sub rosa).
6. kind: legal, logic, academic, everyday, motto, religious, medical, literary.
7. level: 2 educated/advanced, 3 rare or specialist.
8. Valid JSON, straight double quotes, escape internal quotes.

When done, validate: .venv/Scripts/python.exe -c "import json;rows=[json.loads(l) for l in open('work/latin/out_{ID}.jsonl',encoding='utf-8')];print(len(rows))" and fix errors. Reply with only: number of entries kept, rough number skipped, and any problems.
