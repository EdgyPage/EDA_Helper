// What the overlay's note store does, run in Node 22, since a test may start no process. After
// any change to the store, from the repo's top:
//
//     node tests/toolbox/reader_notes_check.mjs
//
// It runs the script `reader-notes-store` of eda_helper/reader_notes.html and writes
// tests/toolbox/reader_notes_checked.json: the script's hash, whether each check held, and the
// file a page saved. test_reader_notes.py holds that record to the script that ships.
//
// noteStore(storage, page, review) keeps one page's notes. It touches no element of the page:
// `storage` is the browser's own, `page` names the page in its Report, and `review` a review
// made for development ('' for none). notesElsewhere(storage, page) lists the notes the browser
// holds for the run's other pages.
import {createHash} from 'node:crypto';
import {readFileSync, writeFileSync} from 'node:fs';
import {join} from 'node:path';
import {runInThisContext} from 'node:vm';

const TEMPLATE = join(import.meta.dirname, '..', '..', 'eda_helper', 'reader_notes.html');
const RECORD = join(import.meta.dirname, 'reader_notes_checked.json');
const PAGE = 'run-explore-orders-1/eda.html';
const OTHER = 'run-explore-orders-1/data_quality.html';

const template = readFileSync(TEMPLATE, 'utf8').replaceAll('\r\n', '\n');
const script = template.match(/<script id="reader-notes-store">([^]*?)<\/script>/)[1];
const {noteStore, notesElsewhere} = runInThisContext(
  `(() => {${script}\nreturn {noteStore, notesElsewhere};})()`);

// The part of localStorage a store uses, on a computer of its own.
function computer() {
  const held = new Map();
  return {
    getItem: key => held.has(key) ? held.get(key) : null,
    setItem: (key, value) => { held.set(key, String(value)); },
    removeItem: key => { held.delete(key); },
    keys: () => [...held.keys()]
  };
}

// A saved file with the wording and the time of its one note changed.
function reworded(file, text, time) {
  const data = JSON.parse(file);
  Object.assign(data.comments[0], {text, time});
  return JSON.stringify(data);
}

const same = (one, other) => JSON.stringify(one) === JSON.stringify(other);
const texts = store => store.all().map(note => note.text).sort();
const refuses = work => { try { work(); return false; } catch { return true; } };
const first = {anchor: 'distributions', artifact: 'table:counts', quote: 'Counted 3 orders',
  text: 'Which "site" is <b>this</b>?\nAsk the café.'};
const second = {anchor: 'distributions', artifact: '', quote: '', text: 'Show the units.'};

let saved = '';
const checks = {
  'a note made is listed with what it is on'() {
    const store = noteStore(computer(), PAGE, '');
    store.add(first);
    const [note] = store.all();
    return note.page === PAGE && note.id !== '' &&
      Object.keys(first).every(key => note[key] === first[key]);
  },
  'two notes made at once have ids of their own'() {
    const store = noteStore(computer(), PAGE, '');
    store.add(first);
    store.add(second);
    return new Set(store.all().map(note => note.id)).size === 2;
  },
  'an edited note keeps its id, its place and its quote'() {
    const store = noteStore(computer(), PAGE, '');
    const {id} = store.add(first);
    store.edit(id, {text: 'Name the site.'});
    const [note] = store.all();
    return store.all().length === 1 && note.id === id && note.text === 'Name the site.' &&
      note.anchor === first.anchor && note.quote === first.quote;
  },
  'a deleted note is gone, also when the page opens again'() {
    const storage = computer();
    const store = noteStore(storage, PAGE, '');
    const {id} = store.add(first);
    store.add(second);
    store.remove(id);
    return same(texts(store), [second.text]) &&
      same(texts(noteStore(storage, PAGE, '')), [second.text]);
  },
  'the page opened again in the same browser has its notes'() {
    const storage = computer();
    const store = noteStore(storage, PAGE, '');
    store.edit(store.add(first).id, {text: 'Name the site.'});
    return same(noteStore(storage, PAGE, '').all(), store.all());
  },
  'a page never shows the notes of another page or review'() {
    const storage = computer();
    noteStore(storage, PAGE, '').add(first);
    return noteStore(storage, OTHER, '').all().length === 0 &&
      noteStore(storage, PAGE, 'review-1').all().length === 0;
  },
  'notes made, edited and saved open the same on another computer'() {
    const store = noteStore(computer(), PAGE, '');
    store.edit(store.add(first).id, {text: 'Name the site, café <b>north</b>.'});
    store.add(second);
    saved = store.file();
    const elsewhere = computer();
    const opened = noteStore(elsewhere, PAGE, '');
    opened.open(saved);
    return store.all().length === 2 && same(opened.all(), store.all()) &&
      same(noteStore(elsewhere, PAGE, '').all(), store.all());
  },
  'opening a file keeps the notes already on the page and doubles none'() {
    const store = noteStore(computer(), PAGE, '');
    store.add(first);
    const file = store.file();
    store.add(second);
    store.open(file);
    return same(texts(store), [first.text, second.text].sort());
  },
  'a later wording in a file replaces the wording here, which stays in the note'() {
    const store = noteStore(computer(), PAGE, '');
    store.add(first);
    const later = reworded(store.file(), 'Name the site.', '2999-01-01T00:00:00.000Z');
    const count = store.open(later);
    const again = store.open(later);
    const [note] = store.all();
    return same(count, {notes: 1, added: 0, changed: 1, older: 0}) &&
      same(again, {notes: 1, added: 0, changed: 0, older: 0}) &&
      store.all().length === 1 && note.text === 'Name the site.' &&
      same(note.earlier.map(each => [each.text, each.quote]), [[first.text, first.quote]]);
  },
  'an earlier wording in a file leaves the wording here, and stays in the note'() {
    const storage = computer();
    const store = noteStore(storage, PAGE, '');
    store.add(first);
    const count = store.open(reworded(store.file(), 'Name it.', '2001-01-01T00:00:00.000Z'));
    store.edit(store.all()[0].id, {text: 'Name the site.'});
    const [note] = noteStore(storage, PAGE, '').all();
    return same(count, {notes: 1, added: 0, changed: 0, older: 1}) &&
      note.text === 'Name the site.' && same(note.earlier.map(each => each.text), ['Name it.']);
  },
  'the earlier wordings travel in the saved file'() {
    const store = noteStore(computer(), PAGE, '');
    store.add(first);
    store.open(reworded(store.file(), 'Name the site.', '2999-01-01T00:00:00.000Z'));
    const elsewhere = noteStore(computer(), PAGE, '');
    elsewhere.open(store.file());
    return same(elsewhere.all(), store.all()) && elsewhere.all()[0].earlier.length === 1;
  },
  'notes on other pages of the run are listed, and of no other run'() {
    const storage = computer();
    noteStore(storage, PAGE, '').add(first);
    noteStore(storage, OTHER, '').add(second);
    noteStore(storage, OTHER, 'review-1').add(first);
    noteStore(storage, 'run-explore-orders-10/eda.html', '').add(first);
    const found = notesElsewhere(storage, PAGE);
    return found.length === 1 && found[0].page === OTHER &&
      same(found[0].notes.map(note => note.text), [second.text]) &&
      same(notesElsewhere({keys() { throw new Error('blocked'); }}, PAGE), []);
  },
  'a file of another page, or no notes file, is refused and changes nothing'() {
    const other = noteStore(computer(), OTHER, '');
    other.add(second);
    const store = noteStore(computer(), PAGE, '');
    store.add(first);
    const bad = [other.file(), 'not JSON', '[]', 'null', '{"comments": 3}'];
    return bad.every(text => refuses(() => store.open(text))) &&
      same(texts(store), [first.text]);
  },
  'a file saved for development keeps its fields, its review and its section order'() {
    const extra = {kind: 'wrong', author: 'user', view: '', round: 2,
      source: 'eda_helper/report.py:12 (confident)'};
    const store = noteStore(computer(), PAGE, 'review-1');
    store.add({...first, ...extra});
    const file = JSON.parse(store.file(['distributions']));
    return file.report === PAGE && file.review === 'review-1' &&
      same(file.sections, ['distributions']) && !Number.isNaN(Date.parse(file.saved)) &&
      Object.keys(extra).every(key => file.comments[0][key] === extra[key]);
  },
  'a file saved before the overlay moved into the Toolbox opens'() {
    const old = {report: PAGE, saved: '2026-12-17T10:00:00Z', review: 'r1', sections: [],
      comments: [{id: 'c1', page: PAGE, anchor: 'distributions', quote: '', kind: 'wording',
        text: 'Name the source file.', author: 'user', view: '', round: 1, source: '',
        artifact: ''}]};
    const store = noteStore(computer(), PAGE, '');
    store.open(JSON.stringify(old));
    return same(texts(store), ['Name the source file.']);
  },
  'a browser that keeps nothing still lists the notes and says they are not kept'() {
    const full = {getItem: () => null, setItem() { throw new Error('full'); }, removeItem() {}};
    const store = noteStore(full, PAGE, '');
    store.add(first);
    const kept = noteStore(computer(), PAGE, '');
    kept.add(first);
    return same(texts(store), [first.text]) && store.isKept() === false && kept.isKept() === true;
  },
  'notes the browser holds in a form it cannot read are left as they are'() {
    const held = [];
    const storage = {getItem: () => 'not JSON', removeItem: key => held.push(key),
      setItem: key => held.push(key)};
    const store = noteStore(storage, PAGE, '');
    store.add(first);
    return held.length === 0 && store.isKept() === false && same(texts(store), [first.text]);
  }
};

const held = {};
for (const [name, check] of Object.entries(checks)) {
  try { held[name] = check() === true; }
  catch (error) { held[name] = false; console.log(`${name}: ${error.message}`); }
}
const record = {script: createHash('sha256').update(script).digest('hex'), checks: held, saved};
writeFileSync(RECORD, JSON.stringify(record, null, 1) + '\n');
const failed = Object.keys(held).filter(name => !held[name]);
console.log(failed.length ? `Failed: ${failed.join('; ')}` : 'Every check held.');
process.exitCode = failed.length ? 1 : 0;
