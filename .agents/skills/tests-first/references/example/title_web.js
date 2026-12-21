// Checks: The game boots and shows its title
// title_test.gd's plan, played in a browser: the page loads, and the game says it's on its title.
module.exports = async ({ checkpoint, validState }) => {
  await checkpoint("START", (s) => validState(s) && s.screen === "title", 60);
};
