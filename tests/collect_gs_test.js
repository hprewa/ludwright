// fingerprints/collect.gs, the Apps Script behind the failure fingerprints' endpoint, run in node with
// stand-ins for the services Apps Script gives it: a spreadsheet that, like Sheets, reads "2-3" as a
// date and "4.8" as a number unless a cell is plain text; a cache, a lock, script properties, URL
// fetches answered from this checkout's fingerprints/schema.json, and triggers.
//   node tests/collect_gs_test.js
// Prints "collect.gs: all cases pass" and exits 0, or names the case that failed and exits 1.
// tests/test_fingerprints.py runs it.
"use strict";
const assert = require("assert");
const crypto = require("crypto");
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const ROOT = path.resolve(__dirname, "..");
const SOURCE = fs.readFileSync(path.join(ROOT, "fingerprints", "collect.gs"), "utf8");
const SCHEMA_TEXT = fs.readFileSync(path.join(ROOT, "fingerprints", "schema.json"), "utf8");
const SCHEMA = JSON.parse(SCHEMA_TEXT);
const SCHEMA_URL = "https://raw.githubusercontent.com/hprewa/ludwright/main/fingerprints/schema.json";
const DAY = 86400000;

// ---------- the stand-ins

function parsed(value, text) {
  // As Sheets reads a value it is given, unless its cell is formatted as plain text.
  if (text || typeof value !== "string") return text ? String(value) : value;
  if (/^-?\d+(\.\d+)?$/.test(value)) return Number(value);
  if (/^\d{1,4}-\d{1,2}(-\d{1,2})?$/.test(value)) return { date: value };
  return value;
}

class Sheet {
  constructor(name) { this.name = name; this.cells = []; this.text = []; this.maxRows = 1000; }
  getMaxRows() { return this.maxRows; }
  insertRowsAfter(after, n) { this.maxRows += n; }
  getLastRow() {
    for (let r = this.cells.length; r > 0; r--) if ((this.cells[r - 1] || []).some((v) => v !== "" && v !== undefined)) return r;
    return 0;
  }
  lastColumn() { return Math.max(1, ...this.cells.map((row) => (row || []).length)); }
  getRange(row, col, rows, cols) {
    assert(row >= 1 && col >= 1 && rows >= 1 && cols >= 1, `a range of ${rows}x${cols} at ${row},${col}`);
    if (row + rows - 1 > this.maxRows) throw new Error("Those rows are out of bounds.");
    const sheet = this;
    return {
      setNumberFormat(format) {
        for (let r = row; r < row + rows; r++) for (let c = col; c < col + cols; c++) {
          sheet.text[r - 1] = sheet.text[r - 1] || [];
          sheet.text[r - 1][c - 1] = format === "@";
        }
        return this;
      },
      setValues(values) {
        assert.strictEqual(values.length, rows, "setValues: the rows don't fit the range");
        values.forEach((line, i) => {
          assert.strictEqual(line.length, cols, "setValues: the columns don't fit the range");
          const r = row + i - 1;
          sheet.cells[r] = sheet.cells[r] || [];
          line.forEach((value, j) => { sheet.cells[r][col + j - 1] = parsed(value, (sheet.text[r] || [])[col + j - 1]); });
        });
        return this;
      },
      getValues() {
        const out = [];
        for (let r = row; r < row + rows; r++) {
          const line = [];
          for (let c = col; c < col + cols; c++) {
            const v = (sheet.cells[r - 1] || [])[c - 1];
            line.push(v === undefined ? "" : v);
          }
          out.push(line);
        }
        return out;
      },
    };
  }
  getDataRange() { return this.getRange(1, 1, Math.max(1, this.getLastRow()), this.lastColumn()); }
  clearContents() { this.cells = []; }
  rows() { return this.getDataRange().getValues(); }
}

function services() {
  const book = { sheets: {} };
  const calls = { fetches: [], logged: [], cachePuts: [] };
  const state = { schemaDown: false, locked: false, cache: {}, properties: {}, triggers: [] };
  const record = (...args) => calls.logged.push(args.join(" "));
  const sandbox = {
    SpreadsheetApp: { getActiveSpreadsheet: () => ({
      getSheetByName: (name) => book.sheets[name] || null,
      insertSheet: (name) => (book.sheets[name] = new Sheet(name)),
    }) },
    ContentService: {
      MimeType: { JSON: "application/json" },
      createTextOutput: (text) => ({ text, setMimeType(mime) { this.mime = mime; return this; } }),
    },
    CacheService: { getScriptCache: () => ({
      get: (key) => (key in state.cache ? state.cache[key] : null),
      put: (key, value, seconds) => { state.cache[key] = value; calls.cachePuts.push([key, seconds]); },
    }) },
    UrlFetchApp: { fetch: (url) => {
      calls.fetches.push(url);
      return state.schemaDown ? { getResponseCode: () => 404, getContentText: () => "404: Not Found" }
        : { getResponseCode: () => 200, getContentText: () => SCHEMA_TEXT };
    } },
    LockService: { getScriptLock: () => ({ tryLock: () => !state.locked, releaseLock: () => {} }) },
    PropertiesService: { getScriptProperties: () => ({
      getProperty: (key) => (key in state.properties ? state.properties[key] : null),
      setProperty: (key, value) => { state.properties[key] = String(value); },
    }) },
    ScriptApp: {
      WeekDay: { MONDAY: "MONDAY" },
      getProjectTriggers: () => state.triggers.slice(),
      deleteTrigger: (trigger) => { state.triggers = state.triggers.filter((t) => t !== trigger); },
      newTrigger: (handler) => {
        const trigger = { handler, getHandlerFunction: () => handler };
        const builder = {
          timeBased: () => builder,
          onWeekDay: (day) => { trigger.weekDay = day; return builder; },
          onMonthDay: (day) => { trigger.monthDay = day; return builder; },
          atHour: (hour) => { trigger.hour = hour; return builder; },
          create: () => { state.triggers.push(trigger); return trigger; },
        };
        return builder;
      },
    },
    console: { log: record, info: record, warn: record, error: record },
    Logger: { log: record },
  };
  vm.createContext(sandbox);
  vm.runInContext(SOURCE, sandbox, { filename: "collect.gs" });
  return { sandbox, book, calls, state };
}

// ---------- rows

function week(date) {
  // The ISO week a date is in, and that week's Thursday, which says its month.
  const d = new Date(Date.UTC(date.getUTCFullYear(), date.getUTCMonth(), date.getUTCDate()));
  const thursday = new Date(d.getTime() + (3 - ((d.getUTCDay() + 6) % 7)) * DAY);
  const jan4 = new Date(Date.UTC(thursday.getUTCFullYear(), 0, 4));
  const monday1 = jan4.getTime() - ((jan4.getUTCDay() + 6) % 7) * DAY;
  const n = 1 + Math.floor((thursday.getTime() - 3 * DAY - monday1) / (7 * DAY));
  return { week: `${thursday.getUTCFullYear()}-W${String(n).padStart(2, "0")}`, month: thursday.toISOString().slice(0, 7) };
}

const NOW = week(new Date());
const BASE = { schema: 1, week: NOW.week, ludwright: "unknown", godot: "4.8", agent: "claude-code", stage: 4,
  slot: "feature-loop", module: "feature-loop", check: "runner.test", verdict: "FAIL", code: "CHECKPOINT_FAILED",
  engine_error: "NONE", attempts: "2-3", minutes: "10-30" };

function row(over) {
  const out = {};
  for (const field of SCHEMA.fields) out[field] = over && field in over ? over[field] : BASE[field];
  return out;
}

const batchId = () => crypto.randomBytes(16).toString("hex");
const post = (env, body) => JSON.parse(env.sandbox.doPost({ postData: { contents: typeof body === "string" ? body : JSON.stringify(body) } }).text);
const stored = (env) => (env.book.sheets.rows ? env.book.sheets.rows.rows().slice(1) : []);

// ---------- the cases

const cases = {
  "a base row fits this checkout's schema, field by field"() {
    assert.deepStrictEqual(Object.keys(row()), SCHEMA.fields);
    for (const [field, value] of Object.entries(row())) {
      if (SCHEMA.values[field]) assert(SCHEMA.values[field].includes(value), `${field}: ${value}`);
      else assert(new RegExp(SCHEMA.patterns[field]).test(value), `${field}: ${value}`);
    }
  },

  "a valid batch is stored as it was sent, with its batch ID"() {
    const env = services();
    const id = batchId();
    const said = post(env, { batch: id, rows: [row(), row({ attempts: "1", minutes: "under 10", stage: 3,
      slot: "walking-skeleton", module: "walking-skeleton", check: "walking-skeleton.clean-boot", code: "BOOT_ERROR",
      engine_error: "USER_ERROR" })] });
    assert.deepStrictEqual(said, { ok: true, stored: 2, rejected: 0 });
    const sheet = env.book.sheets.rows.rows();
    assert.deepStrictEqual(sheet[0], SCHEMA.fields.concat(["batch"]));
    // As text: "2-3" stays the attempts bucket, not a date, and "4.8" Godot's version, not a number.
    assert.deepStrictEqual(sheet[1], SCHEMA.fields.map((f) => String(row()[f])).concat([id]));
    assert.strictEqual(sheet[1][SCHEMA.fields.indexOf("attempts")], "2-3");
    assert.strictEqual(sheet[1][SCHEMA.fields.indexOf("godot")], "4.8");
    assert.strictEqual(sheet[2][SCHEMA.fields.indexOf("engine_error")], "USER_ERROR");
    assert.deepStrictEqual(env.calls.fetches, [SCHEMA_URL]);
    post(env, { batch: batchId(), rows: [row()] });
    assert.deepStrictEqual(env.calls.fetches, [SCHEMA_URL], "the schema is fetched once, then cached");
    assert(env.calls.cachePuts.some(([key, seconds]) => key === "schema" && seconds === 3600));
  },

  "the same batch sent twice is stored once"() {
    const env = services();
    const body = { batch: batchId(), rows: [row(), row()] };
    assert.strictEqual(post(env, body).stored, 2);
    assert.deepStrictEqual(post(env, body), { ok: true, stored: 0, rejected: 0, again: true });
    assert.strictEqual(stored(env).length, 2);
  },

  "a row that doesn't fit the schema is dropped, and counted"() {
    const env = services();
    const extra = Object.assign(row(), { repo: "pixelfox/moon-garden" });
    const missing = row(); delete missing.week;
    const reordered = {}; for (const field of SCHEMA.fields.slice().reverse()) reordered[field] = row()[field];
    const bad = [extra, missing, reordered, row({ code: "MADE_UP" }), row({ stage: "4" }), row({ week: "2026-12-22" }),
      row({ ludwright: "b0d6f2a" }), row({ engine_error: "ERROR: Node not found: \"AdaLovelace\"" }),
      row({ agent: "ada@example.com" }), row({ godot: 4.8 }), null, [1, 2], "a row"];
    const said = post(env, { batch: batchId(), rows: bad.concat([row()]) });
    assert.deepStrictEqual(said, { ok: true, stored: 1, rejected: bad.length });
    assert.strictEqual(stored(env).length, 1);
    assert(!JSON.stringify(env.book.sheets.rows.rows()).includes("Ada"), "nothing of a dropped row is kept");
  },

  "what isn't a batch is refused, and nothing stored"() {
    const env = services();
    const refusals = [
      () => env.sandbox.doPost({}),
      () => env.sandbox.doPost({ postData: { contents: "not json" } }),
      () => env.sandbox.doPost({ postData: { contents: JSON.stringify([row()]) } }),
      () => env.sandbox.doPost({ postData: { contents: JSON.stringify({ batch: "1234", rows: [row()] }) } }),
      () => env.sandbox.doPost({ postData: { contents: JSON.stringify({ batch: batchId().toUpperCase(), rows: [row()] }) } }),
      () => env.sandbox.doPost({ postData: { contents: JSON.stringify({ batch: batchId(), rows: row() }) } }),
      () => env.sandbox.doPost({ postData: { contents: JSON.stringify({ batch: batchId(), rows: Array(51).fill(row()) }) } }),
    ];
    for (const refuse of refusals) assert.strictEqual(JSON.parse(refuse().text).ok, false);
    assert.strictEqual(stored(env).length, 0);
    assert.deepStrictEqual(post(env, { batch: batchId(), rows: Array(50).fill(row()) }), { ok: true, stored: 50, rejected: 0 });
  },

  "an empty batch is a ping: answered, and nothing stored"() {
    const env = services();
    assert.deepStrictEqual(post(env, { batch: batchId(), rows: [] }), { ok: true, stored: 0, rejected: 0 });
    assert.strictEqual(env.book.sheets.rows, undefined);
    assert.strictEqual(JSON.parse(env.sandbox.doGet().text).ok, true);
  },

  "with no schema to check against, nothing is stored and the sender keeps its rows"() {
    const env = services();
    env.state.schemaDown = true;
    const said = post(env, { batch: batchId(), rows: [row()] });
    assert.strictEqual(said.ok, false);
    assert.strictEqual(stored(env).length, 0);
  },

  "a day's rows are capped; a full day refuses the batch, which waits for the next"() {
    const env = services();
    const today = new Date().toISOString().slice(0, 10);
    Object.assign(env.state.properties, { day: today, stored: "4999" });
    const said = post(env, { batch: batchId(), rows: [row(), row()] });
    assert.strictEqual(said.ok, false);
    assert(/full for today/.test(said.error), said.error);
    assert.strictEqual(stored(env).length, 0);
    assert.strictEqual(post(env, { batch: batchId(), rows: [row()] }).stored, 1);
    assert.strictEqual(env.state.properties.stored, "5000");
    Object.assign(env.state.properties, { day: "2026-01-01", stored: "5000" });
    assert.strictEqual(post(env, { batch: batchId(), rows: [row(), row()] }).stored, 2);
    assert.deepStrictEqual([env.state.properties.day, env.state.properties.stored], [today, "2"]);
  },

  "a busy sheet refuses the batch, which waits"() {
    const env = services();
    env.state.locked = true;
    assert.strictEqual(post(env, { batch: batchId(), rows: [row()] }).ok, false);
    assert.strictEqual(stored(env).length, 0);
  },

  "the report ranks signatures by the minutes they cost, and marks those seen in 5 batches"() {
    const env = services();
    for (let i = 0; i < 5; i++) post(env, { batch: batchId(), rows: [row({ minutes: "under 10" })] });
    const costly = { slot: "walking-skeleton", module: "walking-skeleton", stage: 3, check: "walking-skeleton.clean-boot",
      code: "BOOT_WARNING", engine_error: "USER_WARNING", minutes: "more" };
    post(env, { batch: batchId(), rows: [row(costly), row(costly)] });
    env.sandbox.report();
    const report = env.book.sheets.report.rows();
    assert.deepStrictEqual(report[0], ["rank", "slot", "check", "code", "engine_error", "rows", "batches", "minutes", "may be shown"]);
    assert.deepStrictEqual(report.slice(1), [
      ["1", "walking-skeleton", "walking-skeleton.clean-boot", "BOOT_WARNING", "USER_WARNING", "2", "1", "360", "no"],
      ["2", "feature-loop", "runner.test", "CHECKPOINT_FAILED", "NONE", "5", "5", "25", "yes"],
    ]);
  },

  "rows over 12 months old become monthly counts; newer ones stay"() {
    const env = services();
    const old = week(new Date(Date.now() - 400 * DAY));
    post(env, { batch: batchId(), rows: [row({ week: old.week }), row({ week: old.week })] });
    post(env, { batch: batchId(), rows: [row({ week: old.week }), row()] });
    env.sandbox.rollUp();
    const monthly = env.book.sheets.monthly.rows();
    assert.deepStrictEqual(monthly, [["month", "slot", "check", "code", "engine_error", "rows", "batches"],
      [old.month, "feature-loop", "runner.test", "CHECKPOINT_FAILED", "NONE", "3", "2"]]);
    assert.deepStrictEqual(stored(env).map((r) => r[SCHEMA.fields.indexOf("week")]), [NOW.week]);
    // A later roll-up adds to the month's counts, as numbers.
    post(env, { batch: batchId(), rows: [row({ week: old.week })] });
    env.sandbox.rollUp();
    assert.deepStrictEqual(env.book.sheets.monthly.rows()[1].slice(5), ["4", "3"]);
    assert.strictEqual(stored(env).length, 1);
  },

  "setup makes the sheets and the two triggers, once however often it runs"() {
    const env = services();
    env.sandbox.setup();
    env.sandbox.setup();
    assert.deepStrictEqual(Object.keys(env.book.sheets).sort(), ["monthly", "report", "rows"]);
    const triggers = env.state.triggers.map((t) => [t.handler, t.weekDay || null, t.monthDay || null, t.hour]);
    assert.deepStrictEqual(triggers, [["report", "MONDAY", null, 6], ["rollUp", null, 1, 5]]);
  },

  "it logs nothing, and reads nothing of who sent a batch"() {
    for (const name of ["console.", "Logger.", "Session.", "e.parameter", "getActiveUser", "getEffectiveUser"]) {
      assert(!SOURCE.includes(name), `collect.gs uses ${name}`);
    }
    const env = services();
    post(env, { batch: batchId(), rows: [row(), { not: "a row" }] });
    post(env, "not json");
    env.sandbox.report();
    env.sandbox.rollUp();
    assert.deepStrictEqual(env.calls.logged, []);
  },
};

let failed = 0;
for (const [name, run] of Object.entries(cases)) {
  try {
    run();
    console.log(`ok: ${name}`);
  } catch (e) {
    failed += 1;
    console.log(`FAILED: ${name}\n  ${e.stack || e}`);
  }
}
if (failed) {
  console.log(`collect.gs: ${failed} of ${Object.keys(cases).length} cases failed`);
  process.exit(1);
}
console.log("collect.gs: all cases pass");
