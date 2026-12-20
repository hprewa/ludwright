// Play the evaluator page (tools/evaluator/index.html) as a person would, on a site that
// tools/record_run.py wrote: find a run in the table, filter to it, open it, and check its
// verdict, checkpoint timeline, highlighted errors, screenshots and the note's issue link.
//   node tools/check_evaluator.js <evaluator url> <run id> <verdict> [screenshot.png]
// Exit 0 when the page shows the run as recorded, 1 when it doesn't. Needs Playwright.
const { chromium } = require("playwright");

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
    if (verdict !== "PASS") {
      await page.locator("pre.log span.err").first().waitFor({ timeout: 5000 }).catch(() => fail("no error line is highlighted in an open log"));
    }
    const shots = await page.locator(".plays img").count();
    if (shots !== run.web.filter((w) => w.screenshot).length) fail(`${shots} screenshots shown, not ${run.web.filter((w) => w.screenshot).length}`);
    console.log(`run: ${verdict}, ${chips} checkpoints, ${shots} screenshots${verdict !== "PASS" ? ", errors highlighted" : ""}`);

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
