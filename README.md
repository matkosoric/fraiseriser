# Fraiserizer

A quiz for mastering advanced English: rare words, apt idioms, and Latin and
other foreign phrases used in English. A Croatian section does the same for the
learned and foreign-origin words of Croatian. You answer with the mouse (or keys 1–4).
Wrong answers are always the same kind of thing as the right one (an adjective
among adjectives, a Latin tag among Latin tags), so grammar never gives the
answer away. Missed items come back a few questions later and stay in rotation
until you know them. Progress is kept in the browser.

## Run

```powershell
.venv\Scripts\python.exe -m http.server 8000
```

Then open http://localhost:8000/ (it redirects to `web/`).

## Modes

1. Definicija -> rijec (definition → word)
2. Rijec -> odaberi definiciju (word → definition)
3. Hrvatski: definicija → riječ (Croatian vocabulary, defined in Croatian)
4. Hrvatski: riječ → definicija
5. Fraze -> odaberi znacenje (phrase → meaning)
6. Znacenje -> odaberi frazu (meaning → phrase)
7. Latinizam -> odaberi situaciju (Latin/foreign phrase → situation)
8. Situacija -> odaberi latinizam (situation → Latin/foreign phrase)
9. Pitanje (opća kultura) (general-knowledge question)

Plus **Mixed practice**, which draws from all modes with English vocabulary weighted highest.

## Layout

- `web/` — the app (plain HTML, CSS, JS; no build step)
- `data/` — the quiz material, one file per kind; format in [docs/FORMAT.md](docs/FORMAT.md)
  - `words.json` — ~6,200 English words (the SAT 1000 and Barron GRE 3500 lists, rewritten; ~250 from the user's own notebook, which are always asked; ~1,200 learned words found through the Croatian dictionaries)
  - `croatian.json` — ~4,150 learned and foreign-origin Croatian words with Croatian definitions (two Croatian dictionaries of foreign words, merged; everyday and narrowly technical words left out)
  - `phrases.json` — ~2,200 English idioms and catchphrases (two idiom dictionaries and a dictionary of catchphrases, everyday ones left out; many with origins)
  - `foreign.json` — ~1,060 phrases: Latin (a Latin-phrase dictionary and the Croatian dictionaries) plus French, Italian, Greek, German, Spanish
  - `culture.json` — ~4,950 general-knowledge questions (a quiz book, myth, antiquity and history from the Croatian dictionaries, and where famous catchphrases come from): history, science, nature, literature, art, music, film, TV, sport, food and more
- `tools/` — data pipeline (`pip install -r requirements.txt`; how to add a PDF: [docs/FORMAT.md](docs/FORMAT.md#adding-a-new-pdf))
  - `extract_pdf_text.py` — PDF → page-marked text (`--layout` for PDFs that lose word spaces)
  - `split_quiz.py` — pairs a quiz book's questions with the answers at the back
  - `extract_dictionary.py` — the SAT/GRE word-list PDFs → `dictionary.txt`
  - `prepare_word_chunks.py` — `dictionary.txt` → deduplicated raw batches in `work/words/`
  - `prompts/` — instructions for rewriting each kind of material into the data format
  - `merge_words.py` — validates rewritten word entries and merges them into `data/words.json`
  - `merge_entries.py` — the same for `phrases`, `foreign` and `culture`
  - `add_wrong_answers.py` — adds extra wrong answers to general-knowledge questions (3 of up to 6 are shown at random)
  - `check_data.py` — checks all of `data/` before a commit (exit code 1 on errors)
- `work/` — intermediate files of the pipeline (not committed)

Source PDFs and the raw text extracted from them are never committed; only `data/` is.
All entries are rewritten in the app's own words (definitions, examples, situations,
wrong answers); the source books are only used to choose what to include.
