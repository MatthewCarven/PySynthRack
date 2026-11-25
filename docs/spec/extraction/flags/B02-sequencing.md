# Flags — B02-sequencing

Modules: `clock`, `sequencer`, `fader_seq`, `possibility_seq`,
`possibility_selector`, `arpeggiator`, `chord`, `cv_recorder`.
"Probe-confirmed" = reproduced by driving the renderer from a scratch script
(nothing written to the clone).

- **Doc/code — clock post-reset edge numbers are stale.** `docs/MODULES.md:4696`
  says a reset's following pulses come "5512, 11024, 16537… samples later at
  the default 8 Hz". Since the 0..n−1 phase change they are 5513, 11025,
  16538 (`tests/test_clock.py:224` pins `[0, 5513, 11025, 16538]`; line 4698
  of the same doc already says so). Spec follows the code.
- **Undocumented — a live `seed` change rewinds `possibility_seq` /
  `possibility_selector`.** Beyond re-seeding and dropping the take/bag (the
  documented part), it resets the step to *before step 1* and clears the edge
  memory, so if the clock/stepper is high at that moment the next block's
  first sample counts as a rising edge and step 1 fires mid-pulse
  (`src/pysynthrack/audio/renderers/sequencing.py:580-589`, `:720-729`).
  Dragging the panel's seed during playback restarts the bar. `sequencer`
  and `arpeggiator` keep their position on a seed change. Probe-confirmed.
  Spec documents the code.
- **Undocumented — shrinking `steps` in the possibility modules wraps instead
  of clamping.** Next step is (current + 1) mod new `steps`
  (`sequencing.py:617`, `:761`): at step 11, `steps` 16 → 4 plays 4, 1, 2…
  `sequencer` clamps to the new last step first (`modules/sequencer.py:162-163`,
  documented in MODULES.md). Probe-confirmed. Spec documents the code.
- **Apparent bug — `cv_recorder` clocked with a fractional `length`.** The
  buffer is round(`length` × period) samples but the hard sync fires every
  max(1, round-half-even(`length`)) ticks (`sequencing.py:1633`, `:1640`,
  `:1787`), so they disagree: 2.5 → 2.5-tick buffer synced every 2 ticks (last
  half tick never plays); 3.5 → 3.5-tick buffer synced every 4 (wraps, then
  restarts 20 samples later); 0.4 → wraps every 0.4 tick and also syncs each
  tick. The UI drag allows any 0.05 step. Probe-confirmed. Suggest integer
  ticks while clocked, or sync on the buffer boundary.
- **Inconsistency — `chord` live slot enable under a held gate.** At `strum`
  0 the newly enabled row rises at once; at `strum` > 0 it stays silent until
  the next press (both fire `changed`) (`sequencing.py:1374-1394`).
  Probe-confirmed. Spec documents both.
- **Gotcha — `arpeggiator` on a swung clock loses re-triggers.** Gate length
  comes from the last interval only (`sequencing.py:1185-1197`), and a step
  arriving while the gate is still high just continues it. On a swung clock
  the gate after a long (late-offbeat) interval outlasts the following short
  one: at `swing` 0.4 with the default `gate_len` 0.5, only 6 of 11 steps
  produced a rising edge (swing 0.3: 11 of 11). Probe-confirmed. Not in the
  docs.
- **For the shared-conventions chapter — `chord` outputs 4 voice slots, not
  16** (`sequencing.py:1224`). The brief's "mono or 16 voice slots" rule needs
  to allow fewer slots (downstream voice-aware modules and the voice-sum/
  average collapses take any slot count), or a port must pad to 16.
- **Apparent UI bug — junk `possibility_seq` step state breaks the panel.**
  The engine plays any state other than `"0"`/`"1"`/`"?"` as a rest
  (`sequencing.py:572`), but `_pseq_theme` indexes its colour table with the
  raw state outside its try block (`src/pysynthrack/ui/app.py:5662`, from
  `:5810`), so a hand-edited state raises KeyError while the node is built
  and the open fails partway ("Open failed: …"); the tooltip would also call
  it "undecided" (`app.py:5683`). By reading only (needs dearpygui to run).
  `possibility_selector`'s panel normalises states and is safe.
- **Robustness — some params use bare float()/int() conversions** while
  their neighbours use try/except: clock `bpm`, `division`, `pulse_width`
  (`sequencing.py:165-167`) and `bpm_cv_depth` (`:203`), sequencer `steps`
  (`:441`), arpeggiator `octaves` (`:1025`). A non-numeric hand-edited value
  raises inside the render. Also a NaN `bpm` is floored to 1e-6 BPM (the
  clock effectively stops). Low priority.
- **Engine-wide — runtime state outlives patch loads.** Compile drops a
  module's state only if its id disappears or its type changes
  (`src/pysynthrack/audio/numpy_backend.py:1851-1884`; Start recompiles the
  new patch, `app.py:6579`). Loading a different patch whose module #N has
  the same type inherits the old one's state: a clock's phase, a sequencer's
  step, a `cv_recorder`'s recorded loop. Stop/Start keeping state is
  plausibly intended (specs say so); carrying it across patch loads looks
  unintended. Probe-confirmed at the backend (a fresh patch's sequencer #1
  compiled on the same backend resumed at the old patch's step 3).
