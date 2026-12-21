// Checks: Catching 20 fish wins
// win_test.gd's plan, played in a browser: the cat chases every fish until the bucket is full.
const steering = require("./cat.js");

module.exports = async (play) => {
  const { checkpoint, validState } = play;
  const moveCatTo = steering(play);
  await checkpoint("START", validState, 60);
  await checkpoint("READY", (s) => s.session_active && s.input_enabled, 10);
  await checkpoint("COMPLETION", async (s) => {
    await moveCatTo(s, s.progress.fish_x);
    return s.progress.caught === s.progress.to_win && s.screen === "won" && !s.session_active;
  }, 60);
};
