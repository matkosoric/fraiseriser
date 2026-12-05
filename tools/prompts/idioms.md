You are building English idiom entries for a personal language-mastery quiz app ("Fraiserizer"). The user is an advanced non-native speaker who wants to master idiomatic, educated English and remember rare, allusive expressions.

INPUT: work/idioms/raw_{ID}.txt — text extracted from two idiom dictionaries ("document 1.pdf" with origin notes and quotations; "document 3.pdf", British idioms) for the same alphabetical range. Extraction is noisy: stray margin characters (I, !, j, O), broken lines, "•" before example sentences. The first line states your range; edge pages overlap neighbouring ranges, so skip idioms outside your range.
SPEC: docs/FORMAT.md, section "phrases.json". Follow it.

OUTPUT: work/idioms/out_{ID}.jsonl — JSON Lines, one compact object per line, keys in this order:
{"phrase","meaning","example","origin","decoys","level","source"}   ("origin" may be omitted)
Write in batches of ~50 entries (first create the file, then append with a Bash heredoc using >> and a quoted 'EOF' delimiter). Any temporary files go ONLY in work/idioms/tmp_{ID}/ (create it; other agents work in parallel — never use the shared scratchpad).

SELECTION — omit everyday and trivial entries. KEEP an idiom only if an advanced learner gains from it: figurative meaning not guessable from the words; literary, historical, biblical, classical or nautical allusions (Pyrrhic victory, bell book and candle, cut the Gordian knot); idioms common in educated British/American writing and journalism. OMIT: transparent or literal expressions, those every fluent speaker knows (out of this world, clear the air, on the other hand), crude or vulgar slang, narrow regional slang, near-duplicate variants (merge them), mere exclamations. Expect to keep very roughly a third to half of the entries.

RULES
1. Each idiom once. The two books overlap heavily: merge duplicates into one entry and list both sources, e.g. ["document 1.pdf","document 3.pdf"].
2. phrase: canonical form. Verb idioms start with "to" ("to beard the lion in his den"); noun idioms keep their article ("a Pyrrhic victory"); placeholders someone / something / one's. Mention a key variant in parentheses only if both are common ("to cast (or cut) someone adrift" → pick one: "to cut someone adrift").
3. meaning: in YOUR OWN words (do not copy the book), precise, max ~20 words; same grammatical shape as the phrase (verb idiom → "to …"; noun idiom → noun phrase; adjectival → adjective phrase). It must not repeat the idiom's key words.
4. example: one natural sentence of YOUR OWN that uses the idiom (do not copy the book's quotations).
5. origin: optional; one short sentence in your own words, only when the origin is genuinely illuminating (allusion, history, source text).
6. decoys: 3 OTHER real English idioms of the same grammatical kind (all start with "to" if this one does) whose meanings are tempting but different. Not synonyms.
7. level: 2 educated/advanced, 3 rare, literary or old-fashioned. (Level 1 entries should have been omitted.)
8. Valid JSON, straight double quotes, escape internal quotes.

When done, validate: .venv/Scripts/python.exe -c "import json;rows=[json.loads(l) for l in open('work/idioms/out_{ID}.jsonl',encoding='utf-8')];print(len(rows))" and fix errors. Reply with only: number of entries kept, rough number skipped, and any problems.
