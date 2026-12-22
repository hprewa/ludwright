// Ludwright's collection script (SPEC.md, "Failure fingerprints"): the web app that
// tools/fingerprints.py sends failure fingerprints to. It is Google Apps Script, in a Google Sheet
// only Ludwright's maintainer can open, deployed as a web app that runs as its owner and that anyone
// can call: every game sends by default, so it needs no token, and takes only what fits the schema.
//
// doPost takes one batch, {"batch": "<32 hex digits>", "rows": [...]}, of at most 50 rows. Each row is
// checked against fingerprints/schema.json as Ludwright's main has it (cached for an hour): exactly
// its fields, in its order, each a value from its list or one its pattern fits. Rows that fit are
// stored in the "rows" sheet with the batch's ID; the rest are counted and dropped. A batch ID seen in
// the last 6 hours is a request sent twice, and is stored once. At most 5,000 rows are stored a day;
// past that, the batch is refused, and its rows wait on the sender's machine for the next day.
// Nothing about the request is stored or logged: Apps Script doesn't give the script the sender's
// address, and this script keeps only the rows. Every cell is written as plain text, as it was sent:
// Sheets would otherwise read the attempts "2-3" as a date and Godot's "4.8" as a number.
//
// report(), weekly: the signatures (slot, check, code, engine_error), ranked by the minutes they cost
// (each row's minutes bucket at its midpoint: 5, 20, 75, 180), with how many rows and batches each
// came in; only a signature seen in at least 5 batches may be shown outside this sheet.
// rollUp(), monthly: rows whose week is over 12 months old become monthly counts.
// setup(), run once by hand: the sheets and the two triggers.
//
// tests/collect_gs_test.js runs this in node, with stand-ins for Apps Script's services.

var SCHEMA_URL = "https://raw.githubusercontent.com/hprewa/ludwright/main/fingerprints/schema.json";
var ROWS_PER_DAY = 5000;
var SEEN_FOR = 21600; // seconds a batch ID is remembered: CacheService's longest
var SCHEMA_FOR = 3600; // seconds the schema is cached
var KEEP_DAYS = 365; // raw rows, by their week, before they become monthly counts
var SHOWN_FROM = 5; // batches a signature must come in to be shown outside this sheet
var MIDPOINTS = { "under 10": 5, "10-30": 20, "30-120": 75, "more": 180 };
var SIGNATURE = ["slot", "check", "code", "engine_error"];
var REPORT = ["rank", "slot", "check", "code", "engine_error", "rows", "batches", "minutes", "may be shown"];
var MONTHLY = ["month", "slot", "check", "code", "engine_error", "rows", "batches"];

function answer(value) {
  return ContentService.createTextOutput(JSON.stringify(value)).setMimeType(ContentService.MimeType.JSON);
}

function doGet() {
  return answer({ ok: true, about: "Ludwright's failure fingerprints: POST a batch of rows here." });
}

function schema() {
  var cache = CacheService.getScriptCache();
  var text = cache.get("schema");
  if (!text) {
    var response = UrlFetchApp.fetch(SCHEMA_URL, { muteHttpExceptions: true });
    if (response.getResponseCode() !== 200) return null;
    text = response.getContentText();
    cache.put("schema", text, SCHEMA_FOR);
  }
  return JSON.parse(text);
}

// Whether a row fits the schema: exactly its fields, in its order, each a value from its list (of
// the same type: 4 is not "4") or a string its pattern fits.
function fits(row, closed) {
  if (!row || typeof row !== "object" || Array.isArray(row)) return false;
  var fields = Object.keys(row);
  if (fields.length !== closed.fields.length) return false;
  for (var i = 0; i < fields.length; i++) {
    var field = fields[i], value = row[field];
    if (field !== closed.fields[i]) return false;
    if (closed.values[field]) {
      if (closed.values[field].indexOf(value) < 0) return false;
    } else if (closed.patterns[field]) {
      if (typeof value !== "string" || !new RegExp(closed.patterns[field]).test(value)) return false;
    } else {
      return false;
    }
  }
  return true;
}

// Writes `values` into `target` from row `top` down, as plain text.
function write(target, top, values) {
  if (!values.length) return;
  var missing = top + values.length - 1 - target.getMaxRows();
  if (missing > 0) target.insertRowsAfter(target.getMaxRows(), missing);
  var range = target.getRange(top, 1, values.length, values[0].length);
  range.setNumberFormat("@");
  range.setValues(values);
}

function sheet(name, header) {
  var book = SpreadsheetApp.getActiveSpreadsheet();
  var found = book.getSheetByName(name);
  if (found) return found;
  var made = book.insertSheet(name);
  write(made, 1, [header]);
  return made;
}

function rowsSheet(closed) {
  return sheet("rows", closed.fields.concat(["batch"]));
}

function today() {
  return new Date().toISOString().slice(0, 10);
}

function doPost(e) {
  var body;
  try {
    body = JSON.parse(e.postData.contents);
  } catch (err) {
    return answer({ ok: false, error: "the body isn't JSON" });
  }
  var closed = schema();
  if (!closed) return answer({ ok: false, error: "the schema couldn't be read; try again later" });
  if (!body || typeof body !== "object" || Array.isArray(body) || typeof body.batch !== "string" ||
      !new RegExp(closed.batch.pattern).test(body.batch) || !Array.isArray(body.rows)) {
    return answer({ ok: false, error: "a batch is {\"batch\": an ID, \"rows\": [...]}" });
  }
  if (body.rows.length > closed.batch.rows) {
    return answer({ ok: false, error: "a batch has at most " + closed.batch.rows + " rows" });
  }
  var good = body.rows.filter(function (row) { return fits(row, closed); });
  var rejected = body.rows.length - good.length;
  if (!good.length) return answer({ ok: true, stored: 0, rejected: rejected });
  var lock = LockService.getScriptLock();
  if (!lock.tryLock(10000)) return answer({ ok: false, error: "busy; try again later" });
  try {
    var cache = CacheService.getScriptCache();
    if (cache.get("batch:" + body.batch)) return answer({ ok: true, stored: 0, rejected: rejected, again: true });
    var properties = PropertiesService.getScriptProperties();
    var day = today();
    var stored = properties.getProperty("day") === day ? Number(properties.getProperty("stored")) : 0;
    if (stored + good.length > ROWS_PER_DAY) return answer({ ok: false, error: "full for today; try again tomorrow" });
    var rows = rowsSheet(closed);
    var values = good.map(function (row) {
      return closed.fields.map(function (field) { return String(row[field]); }).concat([body.batch]);
    });
    write(rows, rows.getLastRow() + 1, values);
    properties.setProperty("day", day);
    properties.setProperty("stored", String(stored + good.length));
    cache.put("batch:" + body.batch, "1", SEEN_FOR);
    return answer({ ok: true, stored: good.length, rejected: rejected });
  } finally {
    lock.releaseLock();
  }
}

// The rows sheet as objects, without its header.
function records(rows) {
  var all = rows.getDataRange().getValues();
  var header = all[0];
  return all.slice(1).map(function (values) {
    var record = {};
    header.forEach(function (field, i) { record[field] = values[i]; });
    return record;
  });
}

function signature(record) {
  return SIGNATURE.map(function (field) { return record[field]; }).join("|");
}

function report() {
  var closed = schema();
  if (!closed) throw new Error("the schema couldn't be read");
  var groups = {};
  records(rowsSheet(closed)).forEach(function (record) {
    var key = signature(record);
    var group = groups[key] || (groups[key] = { record: record, rows: 0, batches: {}, minutes: 0 });
    group.rows += 1;
    group.batches[record.batch] = true;
    group.minutes += MIDPOINTS[record.minutes] || 0;
  });
  var ranked = Object.keys(groups).map(function (key) { return groups[key]; }).sort(function (a, b) {
    return b.minutes - a.minutes || b.rows - a.rows;
  });
  var out = sheet("report", REPORT);
  out.clearContents();
  var values = [REPORT].concat(ranked.map(function (group, i) {
    var batches = Object.keys(group.batches).length;
    return [String(i + 1)].concat(SIGNATURE.map(function (field) { return group.record[field]; }))
      .concat([String(group.rows), String(batches), String(group.minutes), batches >= SHOWN_FROM ? "yes" : "no"]);
  }));
  write(out, 1, values);
}

// The Thursday of an ISO week, such as 2026-W52: the day that says which month the week is in.
function thursday(week) {
  var m = /^(\d{4})-W(\d{2})$/.exec(week);
  var jan4 = new Date(Date.UTC(Number(m[1]), 0, 4));
  var monday = jan4.getTime() - ((jan4.getUTCDay() + 6) % 7) * 86400000;
  return new Date(monday + (3 + (Number(m[2]) - 1) * 7) * 86400000);
}

function rollUp() {
  var closed = schema();
  if (!closed) throw new Error("the schema couldn't be read");
  var lock = LockService.getScriptLock();
  if (!lock.tryLock(30000)) throw new Error("busy");
  try {
    var rows = rowsSheet(closed);
    var cutoff = Date.now() - KEEP_DAYS * 86400000;
    var kept = [], counts = {};
    records(rows).forEach(function (record) {
      var day = thursday(record.week);
      if (day.getTime() >= cutoff) {
        kept.push(closed.fields.map(function (field) { return String(record[field]); }).concat([record.batch]));
        return;
      }
      var month = day.toISOString().slice(0, 7);
      var key = month + "|" + signature(record);
      var count = counts[key] || (counts[key] = { month: month, record: record, rows: 0, batches: {} });
      count.rows += 1;
      count.batches[record.batch] = true;
    });
    if (!Object.keys(counts).length) return;
    var monthly = sheet("monthly", MONTHLY);
    var all = monthly.getDataRange().getValues();
    var index = {};
    all.slice(1).forEach(function (values, i) { index[values.slice(0, 5).join("|")] = i + 1; });
    Object.keys(counts).forEach(function (key) {
      var count = counts[key];
      var batches = Object.keys(count.batches).length;
      if (index[key] !== undefined) {
        all[index[key]][5] = String(Number(all[index[key]][5]) + count.rows);
        all[index[key]][6] = String(Number(all[index[key]][6]) + batches);
      } else {
        all.push([count.month].concat(SIGNATURE.map(function (field) { return count.record[field]; }))
          .concat([String(count.rows), String(batches)]));
      }
    });
    write(monthly, 1, all);
    rows.clearContents();
    write(rows, 1, [closed.fields.concat(["batch"])].concat(kept));
  } finally {
    lock.releaseLock();
  }
}

function setup() {
  var closed = schema();
  if (!closed) throw new Error("the schema couldn't be read: " + SCHEMA_URL);
  rowsSheet(closed);
  sheet("report", REPORT);
  sheet("monthly", MONTHLY);
  ScriptApp.getProjectTriggers().forEach(function (trigger) {
    if (["report", "rollUp"].indexOf(trigger.getHandlerFunction()) >= 0) ScriptApp.deleteTrigger(trigger);
  });
  ScriptApp.newTrigger("report").timeBased().onWeekDay(ScriptApp.WeekDay.MONDAY).atHour(6).create();
  ScriptApp.newTrigger("rollUp").timeBased().onMonthDay(1).atHour(5).create();
}
