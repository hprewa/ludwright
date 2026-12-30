// Plays a web build in headless Chromium through a web test: a plan of the state
// contract's checkpoints (contract/CONTRACT.md), reading only window.wrightState and
// using real input. Proves the single-threaded export runs without cross-origin
// isolation, as on GitHub Pages.
//   node tools/check_web.js <url of the game's page> <web test .js> [screenshot.png] [--phone]
// A web test is a module exporting an async function, which gets
//   checkpoint(name, reached, seconds)  wait until reached(state) is true, or fail; reached
//                                       may be async, to steer while it waits
//   validState(state)                   the contract's check that every field is there
//   hold(control)                       hold the first key the game publishes for a control
//   release(control)                    let go of it
//   touch(x, y)                         hold a finger on the game, at fractions of its size,
//                                       lifting any finger already down
//   slide(x, y, seconds)                drag the finger that is down to x, y, in a step each
//                                       frame over seconds (0.3 if left out), and keep it down
//   lift()                              lift the finger
//   phone                               true with --phone
// tests/fixtures/game_repo/tests/game_web.js is one. With --phone, the page runs on an
// emulated phone (Pixel 7: small touch screen, no keyboard), so a test touches instead of
// holding keys.
// Exit 0 when every checkpoint is reached, 1 when one is not, 3 when the test itself is
// wrong (VERDICT REPLAN, as with the runner). Needs Playwright.
const path = require("path");
const { chromium, devices } = require("playwright");

const NAMES = ["START", "READY", "PROGRESS", "COMPLETION"];
const REQUIRED = {
  contract: "number", frame: "number", screen: "string", session_active: "boolean",
  input_enabled: "boolean", progress: "object", controls: "object",
};
// Godot's key names, as the game publishes them, to the browser's.
const ARROWS = { Right: "ArrowRight", Left: "ArrowLeft", Up: "ArrowUp", Down: "ArrowDown" };
const browserKey = (name) =>
  /^[A-Z]$/.test(name) ? `Key${name}` : /^[0-9]$/.test(name) ? `Digit${name}` : ARROWS[name] || name;
const validState = (s) =>
  Object.entries(REQUIRED).every(([k, type]) => s[k] !== null && typeof s[k] === type && !Array.isArray(s[k]));

class Replan extends Error {}

async function main(url, testFile, screenshot, phone) {
  let plan;
  try {
    plan = require(path.resolve(testFile));
  } catch (e) {
    console.log(`VERDICT REPLAN the web test did not load: ${e.message}`);
    return 3;
  }
  if (typeof plan !== "function") {
    console.log("VERDICT REPLAN the web test must export an async function");
    return 3;
  }

  const browser = await chromium.launch();
  const context = await browser.newContext(phone ? { ...devices["Pixel 7"] } : {});
  const page = await context.newPage();
  const errors = [];
  page.on("pageerror", (e) => errors.push(String(e)));
  page.on("console", (m) => { if (m.type() === "error") errors.push(m.text()); });
  const state = () => page.evaluate(() => (window.wrightState ? JSON.parse(window.wrightState) : null));
  const reached = [];

  // A plan uses only the contract's names, starts with START and keeps their order; PROGRESS
  // may repeat. A hidden test plays on to COMPLETION; a game's own test of one mechanic stops
  // at that mechanic's checkpoint.
  async function checkpoint(name, isReached, seconds) {
    if (!NAMES.includes(name)) throw new Replan(`unknown checkpoint ${name} (use ${NAMES.join(", ")})`);
    if (!reached.length && name !== "START") throw new Replan("the plan must start with START");
    const furthest = reached.length ? NAMES.indexOf(reached[reached.length - 1]) : 0;
    if (NAMES.indexOf(name) < furthest) {
      throw new Replan(`${name} comes after ${NAMES[furthest]}: a plan keeps the order ${NAMES.join(", ")}`);
    }
    const end = Date.now() + seconds * 1000;
    let s = null;
    while (Date.now() < end) {
      s = await state();
      if (s && (await isReached(s))) {
        console.log(`CHECKPOINT ${name} frame=${s.frame}`);
        reached.push(name);
        return;
      }
      await page.waitForTimeout(50);
    }
    throw new Error(`CHECKPOINT_FAILED ${name} not reached within ${seconds} s state=${JSON.stringify(s)}`);
  }

  async function key(control) {
    if (phone) throw new Replan(`hold("${control}") or release("${control}") on a phone, which has no keyboard: use touch(x, y)`);
    const keys = ((await state()) || {}).controls?.[control] || [];
    if (!keys.length) throw new Error(`the game publishes no key for control ${control}`);
    return browserKey(keys[0]);
  }

  let focused = false;
  async function hold(control) {
    const name = await key(control);
    if (!focused) await page.locator("canvas").click();
    focused = true;
    await page.keyboard.down(name);
  }

  async function release(control) {
    await page.keyboard.up(await key(control));
  }

  let cdp = null;
  let down = false;
  let box = null; // the canvas, looked up once: it stays put, and each look costs a few frames
  async function lift() {
    if (!down) return;
    await cdp.send("Input.dispatchTouchEvent", { type: "touchEnd", touchPoints: [] });
    down = false;
  }

  let at = null; // where the finger is down, in fractions of the canvas
  async function point(x, y) {
    box = box || (await page.locator("canvas").boundingBox());
    return { x: box.x + box.width * x, y: box.y + box.height * y };
  }

  async function touch(x, y) {
    await lift();
    cdp = cdp || (await context.newCDPSession(page));
    await cdp.send("Input.dispatchTouchEvent", { type: "touchStart", touchPoints: [await point(x, y)] });
    down = true;
    at = { x, y };
  }

  async function slide(x, y, seconds = 0.3) {
    if (!down) throw new Replan("slide(x, y) moves a finger that is down: touch(x, y) first");
    const steps = Math.max(1, Math.round(seconds * 60));
    const from = at;
    for (let i = 1; i <= steps; i++) {
      const f = i / steps;
      at = { x: from.x + (x - from.x) * f, y: from.y + (y - from.y) * f };
      await cdp.send("Input.dispatchTouchEvent", { type: "touchMove", touchPoints: [await point(at.x, at.y)] });
      await page.waitForTimeout(1000 / 60);
    }
  }

  try {
    await page.goto(url);
    console.log(`crossOriginIsolated=${await page.evaluate(() => window.crossOriginIsolated)}`);
    await plan({ checkpoint, validState, hold, release, touch, slide, lift, phone });
    if (!reached.length) throw new Replan("the web test adds no checkpoints");
    console.log(`RESULT checkpoints=${reached.length}`);
    return 0;
  } catch (e) {
    if (e instanceof Replan) {
      console.log(`VERDICT REPLAN ${e.message}`);
      return 3;
    }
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
const [url, testFile, screenshot] = args.filter((a) => a !== "--phone");
if (!url || !testFile) {
  console.error("usage: node tools/check_web.js <url> <web test .js> [screenshot.png] [--phone]");
  process.exit(2);
}
main(url, testFile, screenshot, phone).then((code) => process.exit(code));
