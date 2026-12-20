# Dev builds

## What it is

Every branch gets a web build on GitHub Pages, at `https://<owner>.github.io/<repo>/dev/<branch>/`.
The `dev` job plays it in headless Chromium with each web test, with the keyboard and on an
emulated phone by touch, before publishing and again once it is live.
A private game repo's builds are played the same way but never published: Pages is public
whatever the repo's visibility.

## Why it's there

You judge a game by playing it, not by reading a diff, and a dev build is a link you can open on
your phone. A game can also work headless and still break in a browser: the web export, browser
input and phone screens differ. The browser plays catch that before you do.

## See it work

Planted bug `web-only` (`plant.py web-only`): input is ignored in the web export only.
[Open its run in the evaluator](https://hprewa.github.io/ludwright-demo/evaluator/#run=50618616328). You'll see the hidden test PASS headless, then
the first browser play (local, keyboard) FAIL: "PROGRESS not reached within 5 s". Only the browser
caught it. The broken build was never published, because the local plays come before publishing,
and the job stops at the first failure.

## Your part

Play the dev build from the handover card before you merge, on a computer and on your phone.

## How to check it

The dev build's `build.txt` names the commit it was built from; the evaluator says whether the
branch's dev build is still a run's build.
