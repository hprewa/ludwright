// Checks: Missing 3 fish loses
// lose_test.gd's plan, played in a browser: the cat keeps away from every fish.
const steering = require("./cat.js");

module.exports = async (play) => {
  const { checkpoint, validState } = play;
  const moveCatTo = steering(play);
  await checkpoint("START", validState, 60);
  await checkpoint("READY", (s) => s.session_active && s.input_enabled, 10);
  await checkpoint("COMPLETION", async (s) => {
    await moveCatTo(s, s.progress.fish_x < 320 ? 600 : 40);
    return s.progress.misses === 3 && s.screen === "lost" && !s.session_active;
  }, 40);
};
