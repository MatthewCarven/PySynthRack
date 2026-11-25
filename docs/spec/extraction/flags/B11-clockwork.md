# Flags — B11-clockwork

Modules: `euclidean`, `burst`, `bernoulli_gate`, `clock_divider`.
"Probe-confirmed" = reproduced by driving the renderer from a scratch script
outside the clone (nothing written to the clone). Renderer paths are
`src/pysynthrack/audio/renderers/clockwork.py` (abbreviated `rc.py`).

- **Apparent bug: a NaN/inf count CV crashes the engine.** `euclidean.fills_cv`
  and `burst.count_cv` go through a bare round-to-integer at the clock/trigger
  edge (`rc.py:101`, `rc.py:208`). A non-finite value there raises
  (ValueError / OverflowError) and the engine goes silent until the next
  compile (§6.8). This breaks house invariant 5 ("absurd or non-finite CVs
  cannot raise"). It also happens at depth 0 (0 × NaN = NaN), so depth 0 is
  not fully "inert". Probe-confirmed, including through a full
  `render_block_multi`. Spec documents the raise and tells a port to read the
  value as 0.
- **Undocumented: `bernoulli_gate` passes the input's raw values through.**
  The routed output is the input sample wherever it is > 0.5 (`rc.py:587`), not
  1.0: a 0.8 gate comes out as 0.8, and a summed voice-buffer gate with two
  voices high comes out as 2.0. That departs from "emitted gates are exactly
  0/1" (§3.2). Downstream gate inputs still read it as high, but a level-taking
  consumer (VCA, `vel`) sees the odd values. Probe-confirmed. Spec documents
  the code.
- **Doc/code: `bernoulli_gate` toggle at p = 1 starts on B.** Docs say "p = 1
  alternates A/B/A/B" (`docs/MODULES.md:5133`, `modules/clockwork.py:36`). The
  state starts on A and the coin is tossed *before* the gate plays
  (`rc.py:567`, `:594-596`), so the first gate goes to B: B, A, B, A…
  Probe-confirmed. Spec follows the code. Strict alternation (the tested
  property) holds either way.
- **Undocumented: a live `seed` change can split a held gate.** On a seed
  change the renderer also resets the output to A and clears the edge memory
  (`rc.py:563-567`). A gate that is high across the change gets a second,
  fresh decision at the next block's first sample, and its remainder may move
  to the other output. That breaks "routed whole" (`docs/MODULES.md:5128`) and
  can make `count(A) + count(B)` exceed `count(in)` by one (`:5134`).
  Probe-confirmed. Spec documents the code.
- **Inconsistency: a NaN `p` in `bernoulli_gate` reads as p = 0.**
  `probability + p_cv` going non-finite is clamped to 0 (`rc.py:591-592`), so
  every gate goes to B (independent) or stays put (toggle) whatever the knob
  says. `sample_hold` falls back to its knob instead, and §3.5's "non-finite
  reads as no modulation" points the same way. Also, `p_cv` has no depth
  parameter (1:1, `modules/clockwork.py:221`). §3.4 allows 1:1 exceptions, but
  its list does not name this one. Probe-confirmed. Spec documents the code.
- **Quirk: the `euclidean` `fills` knob is not clamped before the CV is
  added.** `fills_eff = clamp(fills + round(depth · cv), 0, steps)` uses the
  raw knob (`rc.py:101`); `burst` clamps its knob first (`rc.py:160`, `:208`).
  The UI `fills` slider goes to 32 whatever `steps` is
  (`ui/app.py:3240-3245`), so steps 8 with fills 20 plays every step, and a −1
  CV at depth 8 still plays every step (20 − 8 = 12 → 8) instead of thinning
  the pattern. Probe-confirmed. Spec documents the code.
- **Possible surprise: `euclidean` has no merge guard.** It has none of the
  `clock_divider`'s no-merge protection (`rc.py:106-132`). (a) A hit while
  `gate` is still high re-arms it with no low sample, so consecutive hits merge
  into one gate whenever `gate_len · I` reaches the next hit: always at
  `gate_len` 1. (b) The step length includes any clock pause, so after a pause
  the first hit's gate is `gate_len` × the pause (e.g. 500 ms after a 1 s
  pause). It holds through the following rests and swallows the next hit.
  (c) Only accented hits re-arm `accent`, so when an unaccented hit re-arms
  `gate` shorter (clock speeding up), a running accent outlasts the gate. That
  contradicts the docstring's "subset of hits" (`modules/clockwork.py:136`)
  in that case: 960 samples of accent with gate low in the probe.
  Probe-confirmed. Spec documents the code.
- **Possible surprise: a free-running `burst` retrigger during a high gate
  merges.** The retrigger clears the pending gates and starts the new gate 0
  on the same sample (`rc.py:203-223`). If a gate was high, the output never
  falls, so a downstream envelope does not retrigger (`env` jumps to 1.0
  silently). Clocked mode is unaffected (the running mirror finishes; the new
  burst starts on a clock edge). Probe-confirmed. Spec documents the code.
- **Robustness: junk parameter values are handled inconsistently.** `euclidean`
  `steps`/`fills`/`rotate`/`accent_fills` and `burst`
  `count`/`division`/`decay`/`spread` use bare int/float conversion
  (`rc.py:39-42`, `:160`, `:172-174`). A non-numeric value in a hand-edited
  patch raises every block (engine silenced). `clock_divider` and
  `bernoulli_gate` fall back to defaults (`rc.py:343-353`, `:551-559`). NaN
  floats land on a rail that depends on the clamp order: `euclidean.gate_len`
  → 0.05, `burst.rate` → 0.5, `burst.spread` → −1, `burst.decay` → 0,
  `clock_divider.swing` → 0.75, `pw` → 0.95. Probe-confirmed. The loader
  accepts such values verbatim (§2.1), so only hand edits reach this. Spec
  mentions the raising keys.
- **Porting note (not a bug): every rounding is round-half-to-even.**
  Pinned numbers depend on it: the divider's `div2` 5512 = round(5512.5) and
  `mult`'s 8269 = 5513 + round(2756.5) at 44.1 kHz. So does the burst's 5512
  spacing at 8 Hz. A port using round-half-away-from-zero will be off by one
  sample there. Likewise `rotate` relies on a non-negative modulo. Stated in
  each module's Reconstruction notes.
