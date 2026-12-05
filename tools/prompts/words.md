You are rewriting English vocabulary entries for a personal vocabulary-mastery quiz app ("Fraiserizer"). The user wants to master advanced, rare English. The source definitions came from scraped SAT/GRE PDFs and are poor: terse synonym lists, extraction junk (Ex., CF., N., ADJ. markers), and sometimes text from a neighbouring entry. Write good entries from your own knowledge; use the source text only as a hint about which sense is meant.

INPUT: work/words/raw_{ID}.jsonl — one JSON object per line: {"word", "hints": [{"source", "pos", "text"}]}.
SPEC: docs/FORMAT.md, section "words.json". Follow it exactly.
EXAMPLES of the expected quality: lines 2-16 of data/words.json.

OUTPUT: work/words/out_{ID}.jsonl — JSON Lines (one compact JSON object per line, no brackets, no blank lines), keys in this order:
{"word","pos","definition","example","synonyms","decoys","level","source"}
- "source": the union of the hint sources, e.g. ["SAT1000","GRE3500"].
- Work in batches of about 60 headwords: write the first batch to the file, then APPEND each further batch (Bash heredoc with >> and a quoted 'EOF' delimiter, or rewrite the file). Never emit the whole file in one call.

RULES (the quiz shows a definition and 4 words of the SAME pos, so the learner must not be able to eliminate answers by grammar or by a giveaway):
1. pos: exactly one of noun/verb/adjective/adverb. Choose the sense most worth learning for an advanced speaker. Emit a second entry for the same headword only for a second clearly distinct, valuable sense (rare; max 2 entries).
2. definition: precise, idiomatic, max ~16 words; grammatical shape matches pos (verb → "to …"; adjective → adjective phrase; noun → noun phrase "a …"/"the …"/mass noun; adverb → adverbial phrase). Never contain the headword or any word of its family. Not a single synonym — capture the nuance that separates it from near-synonyms (lugubrious is not just "sad": "mournful in an exaggerated or gloomy way").
3. example: one natural, memorable sentence using the word that illustrates the meaning.
4. synonyms: 2-5 words that would ALSO correctly answer the definition (the quiz never shows them as wrong answers). Same pos.
5. decoys: exactly 4 DIFFERENT near-miss words of the SAME pos, drawn from the whole of English (NOT just alphabetical neighbours in your input): mix look-alikes/sound-alikes (flout/flaunt, abjure/adjure, venal/venial, imperious/impervious) with words from the same semantic field that mean something clearly different (for "parsimonious": profligate, munificent, abstemious, penurious). They must NOT fit the definition and must not be synonyms or the headword itself. Prefer advanced vocabulary.
6. level: 1 everyday word most fluent adults know (anthem, antler, silt, abbreviate), 2 educated/advanced vocabulary (abate, gullible, accost), 3 rare or literary (abecedarian, lugubrious, accoutre).
7. Valid JSON, straight double quotes, escape internal quotes. Every input headword must appear in the output. Skip nothing.

When done, validate: .venv/Scripts/python.exe -c "import json;rows=[json.loads(l) for l in open('work/words/out_{ID}.jsonl',encoding='utf-8')];print(len(rows))" and fix any error. Also confirm every input headword is present. Reply with only: number of entries written and any problems.
