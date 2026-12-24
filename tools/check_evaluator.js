// Play the evaluator page (tools/evaluator/index.html) as a person would, on a site that
// tools/record_run.py wrote: find a run in the table, filter to it, open it, and check its
// verdict, checkpoint timeline, highlighted errors, screenshots, clips, a dev build beside it,
// the style guide's mood board, failure fingerprints, the reasons to turn a build down, and the
// note's issue link.
//   node tools/check_evaluator.js <evaluator url> <run id> <verdict> [screenshot.png]
// Exit 0 when the page shows the run as recorded, 1 when it doesn't. Needs Playwright.
const { chromium } = require("playwright");

// A picture must load, not only be on the page: a broken link still makes an <img>.
async function loads(img) {
  await img.scrollIntoViewIfNeeded();
  return img.evaluate((i) => i.complete ? i.naturalWidth > 0 : new Promise((ok) => {
    i.addEventListener("load", () => ok(i.naturalWidth > 0)); i.addEventListener("error", () => ok(false)); }));
}

async function main(url, id, verdict, screenshot) {
  const browser = await chromium.launch();
  const page = await browser.newPage();
  const errors = [];
  page.on("pageerror", (e) => errors.push(String(e)));
  const fail = (why) => { throw new Error(why); };
  try {
    const run = await (await page.request.get(new URL(`../runs/${id}/run.json`, url).href)).json();
    await page.goto(url);
    const row = page.locator(`tr[data-run="${id}"]`);
    await row.waitFor({ timeout: 10000 }).catch(() => fail(`run ${id} is not in the table`));
    await page.getByLabel("Verdict").selectOption(verdict);
    if (!(await row.isVisible())) fail(`filtering by ${verdict} hides run ${id}`);
    const others = ["PASS", "FAIL", "REPLAN", "BLOCKED"].find((v) => v !== verdict);
    await page.getByLabel("Verdict").selectOption(others);
    if (await row.isVisible()) fail(`filtering by ${others} still shows run ${id}, a ${verdict} run`);
    await page.getByLabel("Verdict").selectOption("");
    console.log(`table: run ${id} listed, and the verdict filter works`);

    await row.click();
    await page.locator(".why").first().waitFor();
    const shown = (await page.locator(".card .badge").first().textContent()).trim();
    if (shown !== verdict) fail(`the run shows ${shown}, not ${verdict}`);
    const chips = await page.locator(".cp").count();
    const expected = [...run.tests, ...run.web].reduce((n, t) => n + t.timeline.length, 0);
    if (chips < expected) fail(`the timelines show ${chips} checkpoints, not ${expected}`);
    // A run that stopped before any test has no log to highlight: the reason says to read CI's.
    const hasErrors = [...run.tests, ...run.web].some((t) => t.verdict !== "PASS" && t.log);
    if (hasErrors) {
      await page.locator("pre.log span.err.end").first().waitFor({ timeout: 5000 }).catch(() => fail("no open log ends with why it failed, highlighted"));
    }
    const shots = await page.locator(".plays img").count();
    for (const img of await page.locator(".plays img").all()) {
      if (!(await loads(img))) fail(`a screenshot doesn't load: ${await img.getAttribute("src")}`);
    }
    if (shots !== run.web.filter((w) => w.screenshot).length) fail(`${shots} screenshots shown, not ${run.web.filter((w) => w.screenshot).length}`);
    console.log(`run: ${verdict}, ${chips} checkpoints, ${shots} screenshots${hasErrors ? ", errors highlighted" : ""}`);
    // Each clip must load in the browser, as each screenshot must: its video's size read from the file.
    const clips = (run.clips || []).filter((c) => c.clip);
    const videos = page.locator(".clips video");
    if ((await videos.count()) !== clips.length) fail(`${await videos.count()} clips shown, not ${clips.length}`);
    for (const video of await videos.all()) {
      await video.scrollIntoViewIfNeeded();
      const loaded = await video.evaluate((v) => v.readyState >= 1 ? v.videoWidth > 0 : new Promise((ok) => {
        v.addEventListener("loadedmetadata", () => ok(v.videoWidth > 0)); v.addEventListener("error", () => ok(false));
        setTimeout(() => ok(false), 15000); v.load(); }));
      if (!loaded) fail(`a clip doesn't load: ${await video.getAttribute("src")}`);
    }
    console.log(`clips: ${clips.length} shown, each loads`);
    // A dev build beside the run, as on a private repo's dev page (record_run.py --dev-build), must be this run's.
    if (run.dev_url && !/^https?:/.test(run.dev_url)) {
      await page.getByText("(this run's build)").waitFor({ timeout: 5000 }).catch(() => fail(`the dev build at ${run.dev_url} isn't shown as this run's`));
      console.log("dev build: this run's, beside it");
    }
    // The mood board: a swatch for each colour of the palette, each reference, its link, and its picture.
    if (run.style) {
      const swatches = await page.locator(".swatch").count();
      if (swatches !== run.style.palette.length) fail(`${swatches} colours shown, not the palette's ${run.style.palette.length}`);
      const refs = await page.locator(".refs .card").count();
      if (refs !== run.style.references.length) fail(`${refs} references shown, not ${run.style.references.length}`);
      const hrefs = await page.locator(".refs a").evaluateAll((as) => as.map((a) => a.getAttribute("href")));
      for (const r of run.style.references.filter((r) => r.link)) {
        if (!hrefs.includes(r.link)) fail(`the reference ${r.name} doesn't link to ${r.link}`);
      }
      const pictures = page.locator(".refs img");
      const images = run.style.references.filter((r) => r.image).length;
      if ((await pictures.count()) !== images) fail(`${await pictures.count()} reference pictures shown, not ${images}`);
      for (const img of await pictures.all()) {
        if (!(await loads(img))) fail(`a reference picture doesn't load: ${await img.getAttribute("src")}`);
      }
      console.log(`style guide: ${swatches} colours, ${refs} references, ${images} of them pictures, each loads`);
    } else if (!(await page.getByText("No style guide yet").count())) {
      fail("the run has no style guide, and the page doesn't say so");
    }
    const rows = await page.locator("table.prints tbody tr").count();
    const prints = (run.fingerprints || []).length;
    if (rows !== prints) fail(`${rows} failure fingerprints shown, not ${prints}`);
    for (const r of run.fingerprints || []) {
      if (!(await page.locator("table.prints").getByText(r.code, { exact: true }).count())) fail(`the fingerprint ${r.code} isn't shown`);
    }
    await page.getByText(/Turning this build down/).click();
    await page.locator("ul.reasons li code").first().waitFor({ timeout: 5000 }).catch(() => fail("the reasons to turn a build down aren't listed"));
    console.log(`fingerprints: ${prints} shown; the reasons to turn a build down are listed`);

    await page.evaluate(() => { window.open = (u) => { window.__opened = u; }; });
    await page.getByLabel("Note").fill("Checked by check_evaluator.js");
    await page.getByRole("button", { name: /GitHub issue/ }).click();
    const opened = await page.evaluate(() => window.__opened || "");
    if (!opened.startsWith(`https://github.com/${run.repo}/issues/new?`) || !decodeURIComponent(opened).includes("Checked by check_evaluator.js"))
      fail(`the note opens ${opened || "nothing"}, not a prefilled issue in ${run.repo}`);
    console.log("note: opens a prefilled GitHub issue");
    if (errors.length) fail(`page errors:\n  ${errors.join("\n  ")}`);
    if (screenshot) await page.screenshot({ path: screenshot, fullPage: true });
    return 0;
  } catch (e) {
    console.log(`EVALUATOR FAILED ${e.message}`);
    if (screenshot) await page.screenshot({ path: screenshot, fullPage: true }).catch(() => {});
    return 1;
  } finally {
    await browser.close();
  }
}

const [url, id, verdict, screenshot] = process.argv.slice(2);
if (!url || !id || !verdict) {
  console.error("usage: node tools/check_evaluator.js <evaluator url> <run id> <verdict> [screenshot.png]");
  process.exit(2);
}
main(url, id, verdict, screenshot).then((code) => process.exit(code));
