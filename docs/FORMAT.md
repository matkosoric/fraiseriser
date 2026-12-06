# Fraiserizer data format

All quiz content lives in `data/`, one file per kind of material. Every file is a
JSON array of entries, one entry per line (so diffs stay readable). Text is plain
UTF-8: no markdown, no source-list markers such as `Ex.`, `CF.`, `N.`, `ADJ.`.

| File | Content | Quiz modes |
|---|---|---|
| `data/words.json` | English vocabulary: one sense of one headword | definition → word, word → definition |
| `data/croatian.json` | Croatian vocabulary (learned and foreign-origin words), defined in Croatian | definicija → riječ, riječ → definicija |
| `data/phrases.json` | English idioms and set expressions | phrase → meaning, meaning → phrase |
| `data/foreign.json` | Latin (main), French, Greek, German, Italian… phrases used in English | phrase → situation, situation → phrase |
| `data/culture.json` | General-knowledge questions on any subject, popular culture included | general knowledge |

Fields marked *optional* may be left out. `source` names where the entry came
from (`SAT1000`, `GRE3500`, `seed`, the file name of a new PDF, or `notebook`
for words from the user's own vocabulary notebook — those are always asked,
whatever the difficulty setting).

## words.json

```json
{"word": "abase", "pos": "verb", "definition": "to lower someone in rank, dignity or self-respect", "example": "He would not abase himself before the new regime.", "synonyms": ["humiliate", "demean", "degrade"], "decoys": ["abate", "abjure", "absolve", "abrade"], "level": 2, "source": ["SAT1000", "GRE3500"]}
```

- `word` — the headword, lower case unless it is a proper adjective.
- `pos` — exactly one of `noun`, `verb`, `adjective`, `adverb`. The quiz only
  offers wrong answers of the same `pos`.
- `definition` — the meaning of *this* sense, written so that it has the same
  grammatical shape as the word: verbs start with "to …", adjectives read as an
  adjective phrase, nouns as a noun phrase ("a …", "the …", or a mass noun),
  adverbs as an adverb phrase ("in a … manner", "without …"). At most ~16 words.
  It must not contain the headword or a word of the same family.
- `example` — *optional*, one natural sentence that uses the word.
- `synonyms` — words that would also be a correct answer for the definition.
  The quiz never shows them as wrong answers.
- `decoys` — *optional*, 3–5 near-miss words of the same `pos` that a learner
  could confuse with this word (similar look or the same field of meaning) but
  that do **not** fit the definition.
- `level` — 1 everyday word, 2 educated/advanced, 3 rare or literary.
- A headword may have two entries when it has two distinct senses worth learning.

## croatian.json

Croatian vocabulary, mostly learned and foreign-origin words, with definitions
in Croatian. Same shape as `words.json`, plus an optional `origin`.

```json
{"word": "evazivan", "pos": "adjective", "definition": "koji izbjegava izravan odgovor; namjerno nejasan i zaobilazan", "example": "Na novinarsko pitanje dao je evazivan odgovor.", "synonyms": ["izmotavajući", "zaobilazan"], "decoys": ["invazivan", "evokativan", "ekspanzivan", "eksplozivan"], "origin": "lat. evadere 'izaći, umaknuti'", "level": 2, "source": ["document 10.pdf", "document 11.pdf"]}
```

- `word` — standard modern Croatian spelling, lower case unless a proper adjective.
- `pos` — `noun`, `verb`, `adjective` or `adverb` (the English codes, as in `words.json`).
- `definition` — in Croatian, at most ~16 words, with the same grammatical shape
  as the word: verbs as an infinitive phrase ("javno se odreći prijašnjeg
  uvjerenja"), adjectives as an adjective phrase ("koji …", "očit i upadljiv"),
  nouns as a noun phrase, adverbs as an adverbial phrase ("na očit način").
  It must not contain the word or a word of its family.
- `example`, `synonyms`, `decoys`, `level` — as in `words.json`, in Croatian.
- `origin` — *optional*, the source language and word: "lat. evadere 'izaći, umaknuti'".

## phrases.json

```json
{"phrase": "to cross the Rubicon", "meaning": "to take an irrevocable step that commits one to a course of action", "example": "Once the contracts were signed, they had crossed the Rubicon.", "decoys": ["to burn the midnight oil", "to bite the bullet", "to cut the Gordian knot"], "level": 2, "source": ["seed"]}
```

- `phrase` — the canonical form: verb idioms start with "to" ("to cross the
  Rubicon"); placeholders are `someone`, `something`, `one's`.
- `meaning` follows the same shape rule as a word definition.
- `origin` — *optional*, one sentence on where the expression comes from, when
  that helps to remember it.
- `decoys` — *optional*, other real phrases of the same grammatical kind whose
  meaning is close enough to tempt but different.

## foreign.json

```json
{"phrase": "post hoc, ergo propter hoc", "lang": "la", "literal": "after this, therefore because of this", "meaning": "the fallacy of assuming that what follows an event was caused by it", "situation": "Someone claims the new mayor caused the fall in crime because it fell after she took office.", "decoys": ["non sequitur", "petitio principii", "argumentum ad hominem"], "level": 2, "source": ["seed"]}
```

- `lang` — ISO code: `la` Latin, `fr` French, `el` Greek, `de` German, `it` Italian, `es` Spanish.
- `literal` — word-for-word translation.
- `meaning` — what it means when used in English.
- `situation` — a concrete one- or two-sentence scenario where the phrase is the
  apt comment. It must not quote or translate the phrase.
- `decoys` — *optional*, real phrases (any language in this file) that a learner
  could confuse with it. When there are too few, the quiz takes wrong answers
  from entries of the same language and `kind`.
- `kind` — *optional*: `legal`, `logic`, `academic`, `everyday`, `motto`, `religious`, `medical`, `literary`.
- `origin` — *optional*, the author and work it comes from, or a one-sentence note on its history.

## culture.json

```json
{"question": "Which philosopher wrote the Nicomachean Ethics?", "answer": "Aristotle", "wrong": ["Plato", "Epicurus", "Zeno of Citium"], "topic": "philosophy", "level": 2, "source": ["seed"]}
```

- `wrong` — three to six wrong answers of the same kind as `answer`; six is the aim.
  Each time the question is asked, three of them are drawn at random, so a
  question that comes back does not show the same choices.
- `topic` — one of literature, philosophy, antiquity, mythology, religion, art,
  architecture, music (classical), history, science, exploration, language,
  geography, film, television, pop music, sport, games, food, nature, body, technology.
- `level` — 1 most adults know it, 2 an educated adult may know it, 3 demanding.

## Adding a new PDF

Source PDFs and the raw text extracted from them are never committed (see
`.gitignore`); everything intermediate lives in the ignored `work/` folder. Only
the rewritten entries in `data/` go into git.

1. **Extract** the text, one marker per page:
   `python tools/extract_pdf_text.py "<file>.pdf" work/<name>`
   (add `--layout` if words run together without spaces).
   For a quiz book, then pair questions with the answers at the back:
   `python tools/split_quiz.py work/<name> <first answer page>`.
2. **Batch** the text into `work/<kind>/raw_00.txt`, `raw_01.txt`, … of roughly
   80–200 k characters each, cut on page or quiz boundaries. For two books on
   the same material (e.g. two idiom dictionaries), put the same alphabetical
   range of both into one batch so duplicates are merged at the source.
   Plain word lists go through `tools/prepare_word_chunks.py` instead.
3. **Rewrite** each batch with the matching instructions in `tools/prompts/`
   (`words.md`, `idioms.md`, `latin.md`, `quiz.md`, `croatian.md`), copied to
   `work/<kind>/PROMPT.md` and given to one helper per batch with its `{ID}`.
   Each writes `work/<kind>/out_<ID>.jsonl`. Adjust the source file name and
   the selection rules in the copy if the new book differs.
4. **Merge** into `data/`:
   `python tools/merge_words.py` for words (`python tools/merge_words.py work/<kind> data/croatian.json` for Croatian), or
   `python tools/merge_entries.py phrases|foreign|culture work/<kind>`.
   Merging is idempotent: duplicates combine their sources, existing entries win.
5. **Check** everything: `python tools/check_data.py`. Fix any error it reports
   before committing; warnings are worth a look.
