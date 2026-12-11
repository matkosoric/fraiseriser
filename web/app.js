"use strict";

/* ---------- data & settings ---------- */

const DATA = { words: [], croatian: [], phrases: [], foreign: [], culture: [] };
const LANGS = { la: "Latin", fr: "French", el: "Greek", de: "German", it: "Italian", es: "Spanish" };
const OPTIONS = 4;

const MODES = [
  { id: "def2word", title: "Definition → word", sub: "Name the word for the meaning", src: "words", weight: 30 },
  { id: "word2def", title: "Word → definition", sub: "Pick the exact meaning", src: "words", weight: 20 },
  { id: "hrdef2word", title: "Hrvatski: definicija → riječ", sub: "Učene i strane riječi u hrvatskom", src: "croatian", weight: 12 },
  { id: "hrword2def", title: "Hrvatski: riječ → definicija", sub: "Odaberi točno značenje", src: "croatian", weight: 8 },
  { id: "phrase2meaning", title: "Phrase → meaning", sub: "Idioms and set expressions", src: "phrases", weight: 7 },
  { id: "meaning2phrase", title: "Meaning → phrase", sub: "Find the apt expression", src: "phrases", weight: 7 },
  { id: "foreign2situation", title: "Latin & foreign → situation", sub: "Where does the phrase fit?", src: "foreign", weight: 10 },
  { id: "situation2foreign", title: "Situation → Latin & foreign", sub: "Find the apt phrase", src: "foreign", weight: 10 },
  { id: "culture", title: "General knowledge", sub: "History, arts, science, sport, pop culture", src: "culture", weight: 8 },
];
const MIXED = { id: "mixed", title: "Mixed practice", sub: "All modes, weighted towards English vocabulary" };

const STORE_KEY = "fraiserizer.v1";
const store = loadStore();

function loadStore() {
  try {
    const s = JSON.parse(localStorage.getItem(STORE_KEY));
    if (s && s.items) return s;
  } catch (_) { /* ignore */ }
  return { settings: { level: 2, langs: null }, items: {} };
}
function saveStore() {
  localStorage.setItem(STORE_KEY, JSON.stringify(store));
}

/* ---------- helpers ---------- */

const $ = (id) => document.getElementById(id);
// Phones and tablets: no hover, no keyboard, so the hints talk about tapping.
// Some Android phones claim to hover, so a coarse pointer or a phone-sized screen counts too.
const TOUCH = window.matchMedia("(hover: none), (pointer: coarse), (max-width: 480px)").matches;
const rand = (n) => Math.floor(Math.random() * n);
const pick = (arr) => arr[rand(arr.length)];
function shuffle(arr) {
  const a = arr.slice();
  for (let i = a.length - 1; i > 0; i--) {
    const j = rand(i + 1);
    [a[i], a[j]] = [a[j], a[i]];
  }
  return a;
}
function el(tag, cls, text) {
  const n = document.createElement(tag);
  if (cls) n.className = cls;
  if (text != null) n.textContent = text;
  return n;
}

const STOP = new Set(("a an the of to in on for by with without or and as at from into that which who " +
  "whom whose this these those is are be being been it its one's someone something somebody oneself " +
  "very not no any some more most less such so than too also especially usually often " +
  // Croatian
  "koji koja koje kojeg kojem kojim kojih što se je su da ne ili kao po pri iz od do za na uz bez kroz " +
  "nešto nekoga nečega netko neki neka neko nekog nekim osobito obično vrlo jako još samo ali ili te").split(" "));
function contentWords(text) {
  return new Set((text || "").toLowerCase().split(/[^\p{L}']+/u).filter((w) => w.length > 2 && !STOP.has(w)));
}
function overlap(a, b) {
  const A = contentWords(a), B = contentWords(b);
  if (!A.size || !B.size) return 0;
  let n = 0;
  for (const w of A) if (B.has(w)) n++;
  return n / Math.min(A.size, B.size);
}
function sameFamily(a, b) {
  a = a.toLowerCase(); b = b.toLowerCase();
  if (a === b) return true;
  const [s, l] = a.length < b.length ? [a, b] : [b, a];
  if (s.length >= 4 && l.startsWith(s)) return true;
  let p = 0;
  while (p < s.length && s[p] === l[p]) p++;
  return p >= 6;
}
const lower = (s) => (s || "").toLowerCase();
const POS_HR = { noun: "imenica", verb: "glagol", adjective: "pridjev", adverb: "prilog" };
// "to cross the Rubicon" is a verb idiom; "to the letter" or "to my knowledge" is not.
const isVerbPhrase = (s) =>
  /^(not |never )?to (?!(the|a|an|my|one's|his|her|its|their|our|your|this|that|all|some|no|good|best|date|boot|wit|hand))/i.test(s);

/* ---------- indexes ---------- */

// Words are indexed per vocabulary (English "words", Croatian "croatian").
const INDEX = { words: new Map(), croatian: new Map(), phrase: new Map(), foreign: new Map() };
function buildIndexes() {
  for (const src of ["words", "croatian"]) {
    for (const w of DATA[src]) {
      w.key = `${src === "words" ? "w" : "h"}:${lower(w.word)}|${w.pos}|${lower(w.definition).slice(0, 24)}`;
      w._src = src;
      w._syn = new Set((w.synonyms || []).map(lower));
      if (!INDEX[src].has(lower(w.word))) INDEX[src].set(lower(w.word), []);
      INDEX[src].get(lower(w.word)).push(w);
    }
  }
  for (const p of DATA.phrases) { p.key = `p:${lower(p.phrase)}`; INDEX.phrase.set(lower(p.phrase), p); }
  for (const f of DATA.foreign) { f.key = `f:${lower(f.phrase)}`; INDEX.foreign.set(lower(f.phrase), f); }
  for (const c of DATA.culture) c.key = `c:${lower(c.question).slice(0, 60)}`;
}

function poolFor(src) {
  const s = store.settings;
  // Words from the user's own notebook are always asked, whatever the difficulty setting.
  if (src === "words" || src === "croatian") {
    return DATA[src].filter((w) => (w.level || 2) >= s.level || (w.source || []).includes("notebook"));
  }
  if (src === "foreign") return DATA.foreign.filter((f) => !s.langs || s.langs.includes(f.lang));
  return DATA[src];
}

/* ---------- choosing what to ask ---------- */

const session = { mode: null, n: 0, right: 0, streak: 0, queue: [], recent: [], decks: {} };

function stat(key) { return store.items[key]; }

// Each mode deals from its own shuffled deck: every entry is asked once before any repeats
// (entries never seen before come first). Only missed entries come back early.
function dealDeck(mode, pool) {
  const seen = [], unseen = [];
  for (const it of pool) (stat(`${mode.id}:${it.key}`) ? seen : unseen).push(it);
  return [...shuffle(seen), ...shuffle(unseen)]; // popped from the end, so unseen first
}

function chooseItem(mode) {
  const pool = poolFor(mode.src);
  if (!pool.length) return null;
  const k = (item) => `${mode.id}:${item.key}`;
  const window = Math.min(40, Math.floor(pool.length / 2));
  const recent = new Set(session.recent.slice(-window));
  const fresh = (item) => !recent.has(item.key);

  // (Questions missed in this session come back through takeDue, in nextQuestion.)
  const queued = new Set(session.queue.map((q) => q.item));

  // 1. Now and then, something missed in an earlier session.
  if (Math.random() < 0.1) {
    const missed = pool.filter((it) => { const s = stat(k(it)); return s && s.b === 0 && fresh(it) && !queued.has(it); });
    if (missed.length) return pick(missed);
  }

  // 2. Otherwise the next card from the shuffled deck.
  for (let tries = 0; tries < 2; tries++) {
    const deck = session.decks[mode.id] || (session.decks[mode.id] = []);
    while (deck.length) {
      const it = deck.pop();
      if (fresh(it)) return it;
    }
    session.decks[mode.id] = dealDeck(mode, pool);
  }
  return pick(pool);
}

/* ---------- building questions ---------- */

function wordConflicts(target, cand) {
  if (sameFamily(target.word, cand.word)) return true;
  if (target._syn.has(lower(cand.word)) || cand._syn.has(lower(target.word))) return true;
  return overlap(target.definition, cand.definition) >= 0.34;
}

// Wrong words of the same part of speech: curated near-misses first, then look-alikes from the list.
function distractorWords(target, n) {
  const chosen = [];
  const taken = new Set([lower(target.word)]);
  const add = (word, entry) => { taken.add(lower(word)); chosen.push({ word, entry }); };

  for (const d of shuffle(target.decoys || [])) {
    if (chosen.length >= Math.min(2, n)) break;
    const key = lower(d);
    if (taken.has(key) || target._syn.has(key)) continue;
    const entries = INDEX[target._src].get(key);
    if (entries) {
      const same = entries.find((e) => e.pos === target.pos && !wordConflicts(target, e));
      if (same) add(same.word, same);
    } else {
      add(d, null);
    }
  }

  const suffix = lower(target.word).slice(-3);
  const scored = [];
  for (const c of shuffle(DATA[target._src]).slice(0, 600)) {
    if (c.pos !== target.pos || taken.has(lower(c.word)) || wordConflicts(target, c)) continue;
    let score = Math.random() * 2;
    if (lower(c.word).slice(-3) === suffix) score += 2;
    if ((c.level || 2) === (target.level || 2)) score += 1;
    score -= Math.abs(c.word.length - target.word.length) * 0.15;
    scored.push([score, c]);
  }
  scored.sort((a, b) => b[0] - a[0]);
  for (const [, c] of scored) {
    if (chosen.length >= n) break;
    if (taken.has(lower(c.word))) continue;
    add(c.word, c);
  }
  return chosen;
}

// Wrong definitions: meanings of confusable words of the same part of speech.
function distractorDefinitions(target, n) {
  const chosen = [];
  const taken = new Set([lower(target.word)]);
  for (const d of shuffle(target.decoys || [])) {
    if (chosen.length >= Math.min(2, n)) break;
    const e = (INDEX[target._src].get(lower(d)) || []).find((x) => x.pos === target.pos);
    if (e && !taken.has(lower(e.word)) && !wordConflicts(target, e)) { taken.add(lower(e.word)); chosen.push(e); }
  }
  const len = target.definition.length;
  const scored = [];
  for (const c of shuffle(DATA[target._src]).slice(0, 600)) {
    if (c.pos !== target.pos || taken.has(lower(c.word)) || wordConflicts(target, c)) continue;
    const score = Math.random() * 2 - Math.abs(c.definition.length - len) / 15;
    scored.push([score, c]);
  }
  scored.sort((a, b) => b[0] - a[0]);
  for (const [, c] of scored) {
    if (chosen.length >= n) break;
    if (!taken.has(lower(c.word))) { taken.add(lower(c.word)); chosen.push(c); }
  }
  return chosen;
}

function distractorEntries(target, list, n, { field, fits, allowUnknown }) {
  const chosen = [];
  const taken = new Set([lower(target[field])]);
  const index = new Map(list.map((x) => [lower(x[field]), x]));
  for (const d of shuffle(target.decoys || [])) {
    if (chosen.length >= n) break;
    const e = index.get(lower(d));
    if (taken.has(lower(d))) continue;
    if (field === "phrase" && isVerbPhrase(d) !== isVerbPhrase(target.phrase)) continue; // same grammatical shape
    if (e && target.lang && e.lang !== target.lang) continue; // a Latin tag among Latin tags
    if (e) { taken.add(lower(d)); chosen.push({ label: e[field], entry: e }); }
    else if (allowUnknown) { taken.add(lower(d)); chosen.push({ label: d, entry: null }); }
  }
  const tiers = [list.filter((x) => fits(x, 2)), list.filter((x) => fits(x, 1)), list];
  for (const tier of tiers) {
    for (const c of shuffle(tier)) {
      if (chosen.length >= n) break;
      if (taken.has(lower(c[field]))) continue;
      if (overlap(c.meaning || c.answer, target.meaning || target.answer) >= 0.5) continue;
      taken.add(lower(c[field]));
      chosen.push({ label: c[field], entry: c });
    }
  }
  return chosen;
}

function buildQuestion(mode, item) {
  const wrong = OPTIONS - 1;
  switch (mode.id) {
    case "def2word":
    case "hrdef2word": {
      const ds = distractorWords(item, wrong);
      return {
        label: mode.id === "hrdef2word" ? POS_HR[item.pos] : item.pos, prompt: item.definition, grid: true,
        options: [{ text: item.word, right: true, entry: item }, ...ds.map((d) => ({ text: d.word, entry: d.entry }))],
      };
    }
    case "word2def":
    case "hrword2def": {
      const ds = distractorDefinitions(item, wrong);
      return {
        label: mode.id === "hrword2def" ? `${POS_HR[item.pos]} · značenje riječi` : `${item.pos} · meaning of`, prompt: item.word,
        options: [{ text: item.definition, right: true, entry: item }, ...ds.map((d) => ({ text: d.definition, entry: d }))],
      };
    }
    case "phrase2meaning": {
      const ds = distractorEntries(item, DATA.phrases, wrong, {
        field: "phrase", fits: (x) => isVerbPhrase(x.phrase) === isVerbPhrase(item.phrase), allowUnknown: false,
      });
      return {
        label: "what does it mean?", prompt: item.phrase,
        options: [{ text: item.meaning, right: true, entry: item }, ...ds.map((d) => ({ text: d.entry.meaning, entry: d.entry }))],
      };
    }
    case "meaning2phrase": {
      const ds = distractorEntries(item, DATA.phrases, wrong, {
        field: "phrase", fits: (x) => isVerbPhrase(x.phrase) === isVerbPhrase(item.phrase), allowUnknown: true,
      });
      return {
        label: "which phrase means", prompt: item.meaning, grid: true,
        options: [{ text: item.phrase, right: true, entry: item }, ...ds.map((d) => ({ text: d.label, entry: d.entry }))],
      };
    }
    case "foreign2situation": {
      const ds = distractorEntries(item, DATA.foreign, wrong, {
        field: "phrase", allowUnknown: false,
        fits: (x, t) => x.lang === item.lang && (t < 2 || x.kind === item.kind),
      });
      return {
        label: `${LANGS[item.lang] || item.lang} · where does it fit?`, prompt: item.phrase,
        options: [{ text: item.situation, right: true, entry: item }, ...ds.map((d) => ({ text: d.entry.situation, entry: d.entry }))],
      };
    }
    case "situation2foreign": {
      const ds = distractorEntries(item, DATA.foreign, wrong, {
        field: "phrase", allowUnknown: true,
        fits: (x, t) => x.lang === item.lang && (t < 2 || x.kind === item.kind),
      });
      return {
        label: "the apt phrase", prompt: item.situation, long: true, grid: true,
        options: [{ text: item.phrase, right: true, entry: item }, ...ds.map((d) => ({ text: d.label, entry: d.entry }))],
      };
    }
    case "culture": {
      // Up to six wrong answers are stored; each time, three of them are drawn at random.
      const ws = shuffle(item.wrong).slice(0, wrong);
      return {
        label: item.topic || "culture", prompt: item.question,
        grid: [item.answer, ...ws].every((t) => t.length < 28),
        options: [{ text: item.answer, right: true, entry: item }, ...ws.map((t) => ({ text: t, entry: null }))],
      };
    }
  }
  return null;
}

/* ---------- feedback ---------- */

function describe(modeId, entry) {
  const box = document.createDocumentFragment();
  if (!entry) return box;
  if (entry.word) {
    const hr = entry._src === "croatian";
    const head = el("p", "head", entry.word + " ");
    head.append(el("span", "pos", hr ? POS_HR[entry.pos] : entry.pos));
    box.append(head, el("p", null, entry.definition));
    if (entry.example) box.append(el("p", "example", entry.example));
    if (entry.synonyms && entry.synonyms.length) box.append(el("p", "aside", (hr ? "Slično: " : "Close to: ") + entry.synonyms.join(", ")));
    if (entry.origin) box.append(el("p", "aside", (hr ? "Podrijetlo: " : "Origin: ") + entry.origin));
  } else if (entry.lang) {
    const head = el("p", "head", entry.phrase + " ");
    head.append(el("span", "pos", LANGS[entry.lang] || entry.lang));
    box.append(head);
    if (entry.literal) box.append(el("p", "example", "literally “" + entry.literal + "”"));
    box.append(el("p", null, entry.meaning));
    if (entry.origin) box.append(el("p", "aside", entry.origin));
    if (modeId === "foreign2situation" && entry.situation) box.append(el("p", "aside", entry.situation));
  } else if (entry.phrase) {
    box.append(el("p", "head", entry.phrase), el("p", null, entry.meaning));
    if (entry.example) box.append(el("p", "example", entry.example));
    if (entry.origin) box.append(el("p", "aside", entry.origin));
  } else if (entry.question) {
    box.append(el("p", "head", entry.answer));
  }
  return box;
}

function wrongAside(modeId, opt) {
  const e = opt.entry;
  if (!e) return null;
  if (e.word && e._src === "croatian") {
    return modeId === "hrword2def"
      ? `Odabrano značenje pripada riječi „${e.word}”.`
      : `„${e.word}” znači: ${e.definition}.`;
  }
  if (e.word) {
    return modeId === "word2def"
      ? `The meaning you chose belongs to “${e.word}”.`
      : `“${e.word}” means: ${e.definition}.`;
  }
  if (e.lang) {
    return modeId === "foreign2situation"
      ? `That situation calls for “${e.phrase}” (${e.meaning}).`
      : `“${e.phrase}” means: ${e.meaning}.`;
  }
  if (e.phrase) {
    return modeId === "phrase2meaning"
      ? `That is the meaning of “${e.phrase}”.`
      : `“${e.phrase}” means: ${e.meaning}.`;
  }
  return null;
}

/* ---------- quiz flow ---------- */

let current = null;

function startMode(modeId) {
  session.mode = modeId;
  session.n = 0; session.right = 0; session.streak = 0; session.queue = []; session.recent = []; session.decks = {};
  $("home").hidden = true;
  $("quiz").hidden = false;
  const m = modeId === "mixed" ? MIXED : MODES.find((x) => x.id === modeId);
  $("mode-name").textContent = m.title;
  nextQuestion();
}

function pickSubMode() {
  if (session.mode !== "mixed") return MODES.find((m) => m.id === session.mode);
  const live = MODES.filter((m) => poolFor(m.src).length);
  const total = live.reduce((s, m) => s + m.weight, 0);
  let r = Math.random() * total;
  for (const m of live) { r -= m.weight; if (r < 0) return m; }
  return live[0];
}

// A question missed in this session whose turn has come (5–10 questions after the miss),
// in whatever mode it was asked, so Mixed practice brings it back on time too.
function takeDue() {
  let best = -1;
  session.queue.forEach((q, i) => { if (q.at <= session.n && (best < 0 || q.at < session.queue[best].at)) best = i; });
  return best < 0 ? null : session.queue.splice(best, 1)[0];
}

function nextQuestion() {
  let mode, item, q;
  const due = takeDue();
  if (due) { mode = due.mode; item = due.item; q = buildQuestion(mode, item); }
  for (let tries = 0; tries < 10 && !q; tries++) {
    mode = pickSubMode();
    item = mode && chooseItem(mode);
    q = item && buildQuestion(mode, item);
    if (q && q.options.length < 2) q = null;
  }
  if (!q) { goHome(); return; }

  current = { mode, item, q, answered: false, options: shuffle(q.options) };
  $("prompt-label").textContent = q.label;
  $("prompt").textContent = q.prompt;
  $("prompt").classList.toggle("long", !!q.long || q.prompt.length > 110);

  const box = $("options");
  box.innerHTML = "";
  box.classList.toggle("grid", !!q.grid);
  current.options.forEach((opt, i) => {
    const b = el("button", "option", opt.text);
    b.dataset.key = String(i + 1);
    b.addEventListener("click", (e) => {
      if (current.answered) return; // let the click bubble up: it means "continue"
      e.stopPropagation();
      answer(i);
    });
    box.append(b);
  });
  $("feedback").hidden = true;
  $("quiz").classList.remove("awaiting");
  updateScore();
  if (window.scrollY) window.scrollTo(0, 0);
}

function answer(i) {
  if (!current || current.answered) return;
  current.answered = true;
  const opt = current.options[i];
  const ok = !!opt.right;
  const buttons = [...$("options").children];
  buttons.forEach((b, j) => {
    b.classList.add("locked");
    b.tabIndex = -1;
    const o = current.options[j];
    if (o.right) b.classList.add("right");
    else if (j === i) b.classList.add("wrong");
    else b.classList.add("dim");
  });

  const key = `${current.mode.id}:${current.item.key}`;
  const s = store.items[key] || { s: 0, r: 0, b: 0 };
  s.s++; s.t = Date.now();
  if (ok) { s.r++; s.b = Math.min(5, s.b + 1); }
  else {
    // Back after 5–10 other questions, in a slot no other missed question has taken.
    s.b = 0;
    const free = [6, 7, 8, 9, 10, 11].map((d) => session.n + d).filter((at) => !session.queue.some((q) => q.at === at));
    session.queue.push({ mode: current.mode, item: current.item, at: free.length ? pick(free) : session.n + 6 + rand(6) });
  }
  store.items[key] = s;
  saveStore();

  session.n++;
  if (ok) { session.right++; session.streak++; } else session.streak = 0;
  session.recent.push(current.item.key);
  if (session.recent.length > 60) session.recent.shift();

  const fb = $("feedback");
  fb.innerHTML = "";
  fb.className = "feedback " + (ok ? "right" : "wrong");
  const hr = current.mode.src === "croatian";
  const verdict = ok
    ? (session.streak >= 3 ? (hr ? `Točno · ${session.streak} zaredom` : `Right · ${session.streak} in a row`) : (hr ? "Točno" : "Right"))
    : (hr ? "Netočno" : "Not quite");
  fb.append(el("p", "verdict", verdict));
  fb.append(describe(current.mode.id, current.item));
  if (!ok) {
    const aside = wrongAside(current.mode.id, opt);
    if (aside) fb.append(el("p", "aside", aside));
  }
  fb.hidden = false;
  const hint = TOUCH
    ? (hr ? "Dodirni bilo gdje za nastavak" : "Tap anywhere to continue")
    : (hr ? "Klikni bilo gdje ili pritisni Enter za nastavak" : "Click anywhere or press Enter to continue");
  fb.append(el("p", "continue-hint", hint));
  $("quiz").classList.add("awaiting");
  current.answeredAt = Date.now();
  document.activeElement?.blur();
  updateScore();
  // On a small screen the explanation lands below the fold: bring it into view.
  if (fb.getBoundingClientRect().bottom > window.innerHeight) {
    fb.scrollIntoView({ behavior: "smooth", block: "nearest" });
  }
}

function updateScore() {
  const box = $("score");
  box.innerHTML = "";
  if (!session.n) { box.textContent = "no answers yet"; return; }
  box.append(el("b", null, String(session.right)), ` of ${session.n} correct`);
  if (session.streak >= 3) box.append(` · ${session.streak} in a row`);
}

/* ---------- theme ---------- */

function applyTheme() {
  const light = store.settings.theme === "light";
  if (light) document.documentElement.dataset.theme = "light";
  else delete document.documentElement.dataset.theme;
  for (const b of document.querySelectorAll(".theme-toggle")) {
    b.textContent = light ? "☾ Dark" : "☀ Light";
  }
  // Colour of the Android status bar and of the installed app's title bar.
  document.querySelector('meta[name="theme-color"]')?.setAttribute("content", light ? "#f7f5f0" : "#0c0a18");
}
for (const b of document.querySelectorAll(".theme-toggle")) {
  b.addEventListener("click", () => {
    store.settings.theme = store.settings.theme === "light" ? "dark" : "light";
    saveStore();
    applyTheme();
  });
}
applyTheme();

/* ---------- home ---------- */

function goHome() {
  current = null;
  $("quiz").hidden = true;
  $("home").hidden = false;
  renderHome();
  window.scrollTo(0, 0);
}

function mastered(modeIds, pool) {
  let n = 0;
  for (const it of pool) if (modeIds.some((m) => (store.items[`${m}:${it.key}`] || {}).b >= 3)) n++;
  return n;
}

function renderHome() {
  const box = $("modes");
  box.innerHTML = "";
  const anyData = MODES.some((m) => poolFor(m.src).length);

  const mixed = el("button", "mode featured");
  mixed.append(el("span", "mode-title", MIXED.title), el("span", "mode-sub", MIXED.sub));
  mixed.disabled = !anyData;
  mixed.addEventListener("click", () => startMode("mixed"));
  box.append(mixed);

  for (const m of MODES) {
    const pool = poolFor(m.src);
    const b = el("button", "mode");
    b.append(el("span", "mode-title", m.title), el("span", "mode-sub", m.sub));
    const count = pool.length
      ? `${pool.length.toLocaleString()} entries · ${mastered([m.id], pool).toLocaleString()} learned`
      : "No material yet";
    b.append(el("span", "mode-sub", count));
    b.disabled = !pool.length;
    b.addEventListener("click", () => startMode(m.id));
    box.append(b);
  }

  for (const chip of $("level-chips").children) {
    chip.classList.toggle("on", Number(chip.dataset.level) === store.settings.level);
  }

  const langBox = $("lang-chips");
  langBox.innerHTML = "";
  const present = [...new Set(DATA.foreign.map((f) => f.lang))].sort((a, b) => (a === "la" ? -1 : b === "la" ? 1 : a.localeCompare(b)));
  for (const code of present) {
    const on = !store.settings.langs || store.settings.langs.includes(code);
    const c = el("button", "chip" + (on ? " on" : ""), LANGS[code] || code);
    c.addEventListener("click", () => {
      let langs = store.settings.langs || present.slice();
      langs = langs.includes(code) ? langs.filter((x) => x !== code) : [...langs, code];
      store.settings.langs = langs.length === present.length ? null : langs.length ? langs : [code];
      saveStore();
      renderHome();
    });
    langBox.append(c);
  }
  langBox.parentElement.hidden = !present.length;
}

/* ---------- wiring ---------- */

for (const chip of $("level-chips").children) {
  chip.addEventListener("click", () => {
    store.settings.level = Number(chip.dataset.level);
    saveStore();
    renderHome();
  });
}
$("back").addEventListener("click", goHome);
// After an answer, a click anywhere on the quiz screen (except the top bar) moves on.
document.addEventListener("click", (e) => {
  if ($("quiz").hidden || !current || !current.answered) return;
  if (e.target.closest(".topbar")) return;
  if (Date.now() - current.answeredAt < 250) return; // ignore an accidental double-click
  if (window.getSelection && String(window.getSelection()).length) return; // selecting text, not continuing
  nextQuestion();
});
$("reset").addEventListener("click", () => {
  if (confirm("Forget all progress? This cannot be undone.")) {
    store.items = {};
    saveStore();
    renderHome();
  }
});

/* ---------- moving progress between devices ---------- */

// Progress lives in this browser only. Export writes it to a file; import merges a file in,
// keeping for each question whichever record was answered more recently.
$("export").addEventListener("click", () => {
  const blob = new Blob([JSON.stringify({ app: "fraiserizer", version: 1, exported: new Date().toISOString(), items: store.items })],
    { type: "application/json" });
  const a = el("a");
  a.href = URL.createObjectURL(blob);
  a.download = `fraiserizer-progress-${new Date().toISOString().slice(0, 10)}.json`;
  document.body.append(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
});
$("import").addEventListener("click", () => $("import-file").click());
$("import-file").addEventListener("change", async (e) => {
  const file = e.target.files[0];
  e.target.value = "";
  if (!file) return;
  let items;
  try {
    const data = JSON.parse(await file.text());
    items = data && data.app === "fraiserizer" ? data.items : null;
  } catch (_) { items = null; }
  if (!items || typeof items !== "object") { alert("That file is not a Fraiserizer progress file."); return; }
  let added = 0, updated = 0;
  for (const [key, rec] of Object.entries(items)) {
    if (!rec || typeof rec.s !== "number") continue;
    const mine = store.items[key];
    if (!mine) { store.items[key] = rec; added++; }
    else if ((rec.t || 0) > (mine.t || 0)) { store.items[key] = rec; updated++; }
  }
  saveStore();
  renderHome();
  alert(`Progress imported: ${added} new and ${updated} newer records.`);
});

document.addEventListener("keydown", (e) => {
  if ($("quiz").hidden || e.ctrlKey || e.metaKey || e.altKey) return;
  if (current && !current.answered && /^[1-9]$/.test(e.key)) {
    const i = Number(e.key) - 1;
    if (i < current.options.length) answer(i);
  } else if (current && current.answered && (e.key === "Enter" || e.key === " ")) {
    e.preventDefault();
    nextQuestion();
  } else if (e.key === "Escape") {
    goHome();
  }
});

async function load() {
  const files = ["words", "croatian", "phrases", "foreign", "culture"];
  const results = await Promise.all(files.map((f) =>
    fetch(`../data/${f}.json`, { cache: "no-cache" }).then((r) => (r.ok ? r.json() : [])).catch(() => null)));
  files.forEach((f, i) => { DATA[f] = Array.isArray(results[i]) ? results[i] : []; });
  if (results.every((r) => r === null)) {
    const err = $("load-error");
    err.textContent = location.protocol === "file:"
      ? "Could not load the word lists. Open the app through a local server: run "
        + "“python -m http.server 8000” in the fraiseriser folder, then visit http://localhost:8000/web/"
      : "Could not load the word lists. Check the internet connection and reload the page.";
    err.hidden = false;
  }
  buildIndexes();
  renderHome();
}

load();

// Offline use and "Add to home screen": the service worker keeps a copy of the app and its data.
if ("serviceWorker" in navigator && location.protocol !== "file:") {
  navigator.serviceWorker.register("sw.js").catch(() => { /* the app works without it */ });
}
