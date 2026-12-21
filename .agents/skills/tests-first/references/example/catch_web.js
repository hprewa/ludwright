// Checks: A fish that lands on the cat is caught
// catch_test.gd's plan, played in a browser: the cat chases where the next fish will land.
const steering = require("./cat.js");

module.exports = async (play) => {
  const { checkpoint, validState } = play;
  const moveCatTo = steering(play);
  let before = null; // the counts when this try began
  await checkpoint("START", validState, 60);
  await checkpoint("READY", (s) => s.session_active && s.input_enabled, 10);
  await checkpoint("PROGRESS", async (s) => {
    if (!before || s.progress.misses !== before.misses) before = { ...s.progress };
    await moveCatTo(s, s.progress.fish_x);
    return s.progress.caught === before.caught + 1 && s.progress.misses === before.misses;
  }, 30);
};
