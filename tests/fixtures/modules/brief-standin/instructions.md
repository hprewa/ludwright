# A stand-in brief module

Ludwright's test fixture: a second module for the brief slot, which a game picks with
`"modules": {"brief": "brief-standin"}` in its ludwright.json. It does what the brief skill does in
fewer words: write design.md from the template, run `python3 .ludwright/tools/stages.py brief` until
it passes, and show it to the person for approval. Its evals are the slot's contract: the fixture
game's design.md passes the brief check, and the same brief with its camera line taken out fails it.
