# Style guide

## What it is

The rest of stage 1, after the brief: `style-guide.md`, the game's look, written down before
anything is drawn. The style guide skill (`.agents/skills/style-guide/`) writes it from the brief,
your words and one round of questions: one line for the look, a palette of colours in
`style/palette.gpl`, the main character's height in pixels, the outline, and 5 to 10 references,
each with the one thing to take from it. `tools/stages.py style-guide` checks it, and the
evaluator shows it on every run as a mood board.

## Why it's there

Every image the game gets later, made by an AI tool, taken from a pack or drawn by a person, is
checked against it: its colours against the palette, its size against the character's height, its
edges against the outline. Without one, each picture drifts a little from the last, and the game
looks like several games. The repo is public, so the check also keeps out any reference picture
whose licence doesn't let it be published: those stay links.

## See it work

There is no planted run: the demo has no style guide. The next game made with Ludwright makes the
first one in a real game repo, and its runs will show the mood board. To watch the check catch a
mistake, in a game repo with a style guide, put `255 0 255	key` in `style/palette.gpl` and run
`python3 .ludwright/tools/stages.py style-guide`: it fails with "the key colour". Ludwright's own
tests plant 27 such mistakes.

## Your part

Answer the questions, or say "you pick", and bring pictures of your own if you have them. Look at
the mood board, check each line marked *(guessed)*, and approve it by merging its step, or say
what to change.

## How to check it

`python3 -m unittest tests.test_stages.StyleGuideCheckTest`: the fixture's style guide passes, each
planted mistake fails for its reason, licences are told apart, the skill's example passes, and its
template fails until it's filled. `python3 -m unittest tests.test_record_run` checks what the mood
board is made from.
