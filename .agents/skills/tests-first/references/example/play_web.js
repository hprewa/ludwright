// Checks: Play starts
// play_test.gd's plan, played in a browser: the title gives way to play by itself.
module.exports = async ({ checkpoint, validState }) => {
  await checkpoint("START", validState, 60);
  await checkpoint("READY", (s) => s.screen === "play" && s.session_active && s.input_enabled &&
    s.progress.caught === 0 && s.progress.misses === 0, 10);
};
