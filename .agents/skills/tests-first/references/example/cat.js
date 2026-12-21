// What Boat Cat's web tests that chase or dodge fish share. moveCatTo(state, x) holds the control
// that brings the cat to x (on a phone, a finger on that half of the game), and lets go there.
// In a browser a change of input takes a few frames to arrive, a finger more than a key, and the
// cat goes on moving meanwhile: about as far as it went since the last read. So it lets go that
// much early.
module.exports = ({ hold, release, touch, lift, phone }) => {
  let held = "";
  let lastX = null;
  return async (s, x) => {
    const catX = s.progress.cat_x;
    const early = lastX === null ? 0 : Math.abs(catX - lastX);
    lastX = catX;
    const want = catX < x - 10 - early ? "move_right" : catX > x + 10 + early ? "move_left" : "";
    if (want === held) return;
    if (phone) {
      if (want) await touch(want === "move_right" ? 0.75 : 0.25, 0.5);
      else await lift();
    } else {
      if (held) await release(held);
      if (want) await hold(want);
    }
    held = want;
  };
};
