# Evaluator

## What it is

A page on each game repo's Pages site, `https://<owner>.github.io/<repo>/evaluator/`, with every
CI run, passed or not. The table filters by verdict and branch. A run shows its verdict and why,
each test's and web play's checkpoint timeline, final state, log with errors highlighted, and
screenshots, each test's 60 fps clip, links to the CI run, the commit and the dev build, and a note box that opens a
prefilled GitHub issue. The `record` job writes it after every run (`tools/record_run.py`).

## Why it's there

A results file is a blob of text. To judge a run, a person needs to see how far the game got,
where it stopped, what it looked like and how it moved, and to say what should change in one place.

## See it work

Planted bug `never-wins` (`plant.py never-wins`): the box reaches the goal but the game never says
you won. [Open its run in the evaluator](https://hprewa.github.io/ludwright-demo/evaluator/#run=50618612473). You'll see FAIL, "COMPLETION not
reached": the timeline's first three checkpoints green, COMPLETION red, and in the open log the
failed line highlighted. Write a note and press the button to get a prefilled issue.

The evaluator also checks itself: before a run is published, `tools/check_evaluator.js` opens the
page and checks it shows the run as recorded, so a broken page is never published.

## Your part

Open runs here instead of reading raw results; use the note to ask for changes.

## How to check it

`python3 -m unittest tests.test_record_run`, and `node tools/check_evaluator.js <evaluator url>
<run id> <verdict>` against any run.
