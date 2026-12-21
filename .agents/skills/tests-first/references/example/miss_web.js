// Checks: A fish that lands away from the cat is missed
// miss_test.gd's plan, played in a browser: the cat waits at the far end from the next fish.
const steering = require("./cat.js");

module.exports = async (play) => {
  const { checkpoint, validState } = play;
  const moveCatTo = steering(play);
  let before = null; // the counts when this try began
  await checkpoint("START", validState, 60);
  await checkpoint("READY", (s) => s.session_active && s.input_enabled, 10);
  await checkpoint("PROGRESS", async (s) => {
    if (!before || s.progress.caught !== before.caught) before = { ...s.progress };
    await moveCatTo(s, s.progress.fish_x < 320 ? 600 : 40);
    return s.progress.misses === before.misses + 1 && s.progress.caught === before.caught;
  }, 30);
};
