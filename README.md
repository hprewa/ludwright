# Ludwright and WrightBench

- **Ludwright**: a gated process for making Godot 4.8 games with agents, one step at a time.
- **WrightBench**: a benchmark that scores agent systems by playing the games they make, using hidden tests.

Start with `SPEC.md` (the plan), then `PROGRESS.md` (where we are). `DECISIONS.md` logs every
non-obvious choice. `spikes/` holds the headless physics and input probes that proved Godot runs
in the cloud workspace:

```
godot --headless -s spikes/probe.gd        # exit 0: player landed and moved
godot --headless -s spikes/input_probe.gd  # exit 0: held right arrow was read
```
