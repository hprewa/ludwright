// Web test for the fixture game: game_test.gd's plan, played in a browser by
// tools/check_web.js with the keyboard or, on a phone, a finger.
// Checks: The game boots and shows its title
// Checks: The title gives way to play
// Checks: Holding `move_right` moves the box
// Checks: Reaching the goal wins
module.exports = async ({ checkpoint, validState, hold, touch, phone }) => {
  await checkpoint("START", validState, 60);
  // Nothing has moved before the input, so progress can only come from it.
  await checkpoint("READY", (s) => s.session_active && s.input_enabled && s.progress.x === 0, 10);
  if (phone) await touch(0.5, 0.5); // the demo moves while a finger is held on it
  else await hold("move_right");
  await checkpoint("PROGRESS", (s) => s.progress.x > 0, 5);
  await checkpoint("COMPLETION", (s) => s.screen === "won" && !s.session_active, 15);
};
