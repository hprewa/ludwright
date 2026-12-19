// Plays a web build in headless Chromium through the contract's checkpoints,
// reading only window.wrightState (contract/CONTRACT.md) and pressing real keys.
// Proves the single-threaded export runs without cross-origin isolation, as on
// GitHub Pages.
//   node tools/check_web.js <url of the game's index.html> [screenshot.png] [--phone]
// With --phone, the page runs on an emulated phone (Pixel 7: small touch screen,
// no keyboard) and PROGRESS holds a finger on the game instead of a key.
// Exit 0 when every checkpoint is reached, 1 otherwise. Needs Playwright.
const { chromium, devices } = require("playwright");

const KEYS = { Right: "ArrowRight", Left: "ArrowLeft", Up: "ArrowUp", Down: "ArrowDown" };

async function main(url, screenshot, phone) {
  const browser = await chromium.launch();
  const page = await (phone ? browser.newContext({ ...devices["Pixel 7"] }) : browser.newContext()).then((c) => c.newPage());
  const errors = [];
  page.on("pageerror", (e) => errors.push(String(e)));
  page.on("console", (m) => { if (m.type() === "error") errors.push(m.text()); });
  const state = () => page.evaluate(() => (window.wrightState ? JSON.parse(window.wrightState) : null));

  async function checkpoint(name, reached, seconds) {
    const end = Date.now() + seconds * 1000;
    let s = null;
    while (Date.now() < end) {
      s = await state();
      if (s && reached(s)) {
        console.log(`CHECKPOINT ${name} frame=${s.frame}`);
        return;
      }
      await page.waitForTimeout(50);
    }
    throw new Error(`CHECKPOINT_FAILED ${name} not reached within ${seconds} s state=${JSON.stringify(s)}`);
  }

  try {
    await page.goto(url);
    console.log(`crossOriginIsolated=${await page.evaluate(() => window.crossOriginIsolated)}`);
    await checkpoint("START", (s) => s.contract === 1 && typeof s.screen === "string", 60);
    await checkpoint("READY", (s) => s.session_active && s.input_enabled && s.progress.x === 0, 10);
    const canvas = page.locator("canvas");
    if (phone) {
      // A finger pressed on the middle of the game and held there.
      const box = await canvas.boundingBox();
      const point = { x: box.x + box.width / 2, y: box.y + box.height / 2 };
      const cdp = await page.context().newCDPSession(page);
      await cdp.send("Input.dispatchTouchEvent", { type: "touchStart", touchPoints: [point] });
    } else {
      await canvas.click();
      await page.keyboard.down(KEYS[(await state()).controls.move_right[0]]);
    }
    await checkpoint("PROGRESS", (s) => s.progress.x > 0, 5);
    await checkpoint("COMPLETION", (s) => s.screen === "won" && !s.session_active, 15);
    console.log("RESULT checkpoints=4");
    return 0;
  } catch (e) {
    console.log(e.message);
    if (errors.length) console.log(`browser errors:\n  ${errors.join("\n  ")}`);
    return 1;
  } finally {
    if (screenshot) await page.screenshot({ path: screenshot });
    await browser.close();
  }
}

const args = process.argv.slice(2);
const phone = args.includes("--phone");
const [url, screenshot] = args.filter((a) => a !== "--phone");
if (!url) {
  console.error("usage: node tools/check_web.js <url> [screenshot.png] [--phone]");
  process.exit(2);
}
main(url, screenshot, phone).then((code) => process.exit(code));
