You are building entries for the Croatian vocabulary part of a personal language-mastery quiz app ("Fraiserizer"). The user is an educated native speaker of Croatian who wants to master the learned, rare and foreign-origin words of Croatian (and, through them, advanced English). Work from your own knowledge; the source text only tells you which word and sense is meant.

INPUT: work/hr/raw_{ID}.txt — one dictionary entry per line, in alphabetical order, from two Croatian dictionaries of foreign words:
- lines starting "[A]" come from "document 10.pdf" (clean text);
- lines starting "[B]" come from "document 11.pdf" (a scan: expect OCR errors such as "tat." for "lat.", "franc," for "franc.", "/" or "?" inside words, several entries run together on one line).
The same word often appears in both: make ONE entry and give it both sources. Long entries are cut off with "…".

SPEC: docs/FORMAT.md, section "croatian.json". Follow it exactly.

OUTPUT 1 — work/hr/out_{ID}.jsonl: Croatian entries, JSON Lines, one compact object per line, keys in this order:
{"word","pos","definition","example","synonyms","decoys","origin","level","source"}

SELECTION — keep roughly a quarter to a third of the lines:
- KEEP words an educated adult meets in serious newspapers, essays, literature, law, politics, philosophy, religion, art and music criticism, and may not know precisely: evazivan, sinekura, kverulant, apologet, eklatantan, inherentan, implicitan, hermetičan, efemeran, katarza, nepotizam, epigon, sofizam, diletant, eskapizam, apodiktičan, konsenzus, ekvivokacija.
- KEEP colourful older loanwords (Turkish, German, Italian, Hungarian) that still live in literature or regional speech — aferim, kirajdžija, đuture, šlampav, fajrunt, bauštela, ćeif, avlija, rabota, šuster — at level 3 (or 2 if widely known).
- SKIP everyday words every adult knows (auto, banka, salama, pinceta, kava, televizija, problem, ideja), narrow technical and scientific jargon (chemical compounds, diseases, anatomical parts, species, minerals, machine parts, printing, shipping and accounting terms), abbreviations, prefixes and suffixes, proper names, bare cross-references ("v. …"), and mere spelling or inflection variants of a word you already have.

RULES (the quiz shows a definition and four words of the SAME pos, or a word and four definitions, so nothing may give the answer away):
1. word: the standard modern Croatian spelling (correct OCR errors; prefer the ijekavian standard form and the -irati verb form over -ovati/-isati variants). Lower case unless it is a proper adjective.
2. pos: exactly one of noun, verb, adjective, adverb (these English codes). One entry per sense worth learning; a second entry for the same word only for a second clearly distinct and valuable sense.
3. definition: in Croatian, in YOUR OWN words (never copy the dictionary's wording), precise, at most ~16 words, catching the nuance that separates it from near-synonyms. Same grammatical shape as the word:
   - verb → infinitive phrase: "javno se odreći prijašnjeg uvjerenja", "prikazivati nešto boljim nego što jest";
   - adjective → adjective phrase: "koji izbjegava izravan odgovor; namjerno nejasan", "očit i upadljiv, koji svima bode oči";
   - noun → noun phrase: "unosan položaj koji donosi plaću, a gotovo ništa posla";
   - adverb → adverbial phrase: "na očit, upadljiv način".
   Never contain the word itself or a word of its family (no "evazija" in the definition of "evazivan", no "apologija" for "apologet").
4. example: one natural Croatian sentence that uses the word and makes the meaning clear.
5. synonyms: 1–5 Croatian words (native or foreign) that would ALSO be a correct answer for the definition; the quiz never shows them as wrong answers. Same pos.
6. decoys: 3–5 real Croatian words of the SAME pos that a learner could confuse with it but that do NOT fit the definition — look-alikes (evazivan / invazivan / evokativan, eminentan / imanentan, efektan / efektivan, kolaborirati / koroborirati) and words from the same field with a clearly different meaning. Prefer learned, foreign-origin words. Never synonyms, never the word itself.
7. origin: short, e.g. "lat. evadere 'izaći, umaknuti'", "grč. katharsis 'čišćenje'", "tur. aferin 'bravo'".
8. level: 1 known to most adults, 2 educated/advanced, 3 rare, learned or literary.
9. source: ["document 10.pdf"], ["document 11.pdf"] or both, from the [A]/[B] lines the entry draws on.

OUTPUT 2 — work/hr/en_{ID}.jsonl: English words. Many of these words have an English counterpart (sinekura → sinecure, kverulant → querulous, apodiktičan → apodictic, ekvivokacija → equivocation). When that English word is ADVANCED (level 2–3 by the scale in docs/FORMAT.md, section "words.json") and is NOT already in data/words.json (check with the Grep tool: pattern "\"word\": \"<word>\""), write an English entry for it following tools/prompts/words.md rules 1–6 and the words.json spec, keys in this order:
{"word","pos","definition","example","synonyms","decoys","level","source"} with source ["document 10.pdf"] (or document 11). Skip common English words (evasive, aggression, consensus). One English entry per English word, even if several Croatian words lead to it.

HOW TO WORK
- Read the input in chunks of about 150 lines (Read tool with offset and limit).
- Write each chunk's results with the Write tool to work/hr/tmp_{ID}/c01.jsonl, c02.jsonl, … and English entries to work/hr/tmp_{ID}/e01.jsonl, e02.jsonl, … (shell heredocs are too large for the Windows shell — do not use them). Other helpers run in parallel: use only your own tmp_{ID} folder.
- At the end concatenate the chunk files in order into work/hr/out_{ID}.jsonl and work/hr/en_{ID}.jsonl (an empty en file is fine).
- Validate both, and fix any error:
  .venv/Scripts/python.exe -c "import json;a=[json.loads(l) for l in open('work/hr/out_{ID}.jsonl',encoding='utf-8') if l.strip()];b=[json.loads(l) for l in open('work/hr/en_{ID}.jsonl',encoding='utf-8') if l.strip()];print(len(a),len(b))"
- Touch no other files.

Reply briefly: Croatian entries written, English entries written, rough number of lines skipped, and any problems.
