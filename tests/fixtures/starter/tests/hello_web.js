// The hello world's web test: hello_test.gd's plan, played in a browser by Ludwright's
// tools/check_web.js, with the keyboard and on a phone. Stage 2 takes it out with its test.
module.exports = async ({ checkpoint, validState }) => {
  await checkpoint("START", (s) => validState(s) && s.screen === "hello" && s.frame >= 60, 60);
};
