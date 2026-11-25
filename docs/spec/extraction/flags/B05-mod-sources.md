# Flags — B05-mod-sources

Modules: `lfo`, `adsr`, `ad_envelope`, `function_generator`, `noise`,
`sample_hold`, `slew`, `drift`, `chaos`, `shift_random`.
Paths are relative to the repo root (HEAD 486bbe9). "Measured" means reproduced
by driving the renderer from a scratch script outside the clone. Renderer lines
are in `src/pysynthrack/audio/renderers/mod_sources.py` (shortened to `ms.py`).

## Apparent bugs
- **noise: a negative `seed` crashes the render.** The seed is read with no clamp
  (`ms.py:2108-2111`) and goes straight into the generator constructor
  (`ms.py:2130-2132`), which rejects negative values. Measured: `seed` −3 makes
  the render error, which silences the engine (§6.8). Every other seeded module
  in this batch clamps with `max(0, seed)` (`ms.py:68`, `:223`, `:1412`,
  `:2288`, `:2643`). The UI drag stops at 0, so only a hand-edited patch can
  trigger it. Spec documents the crash.
- **slew: a non-finite input poisons the exponential shape for good.** The
  one-pole carries its running value (`ms.py:1986-1988` symmetric,
  `:2016-2018` asymmetric), so one NaN sample makes every later sample NaN
  until `in` is unpatched or the row count changes. Measured. The linear shape
  recovers but not cleanly: on the sample after a NaN it snaps straight to the
  input with no slew (`ms.py:2032-2038`). This is the same defect class as the
  oscillator's NaN `freq_cv` (B10 flag).
- **function_generator: a time change mid-stage makes `out` step.** The stage
  keeps its elapsed sample count and divides it by the new length
  (`ms.py:1186-1205`), so a `rise`/`fall` edit, or any block-to-block change in a
  rate CV's mean, jumps the level. Measured: loop mode with rise 0.05 s and a
  `rate_cv` step from 0 to +0.5 at a block seam jumps 0.232 → 0.329 (normal
  per-sample step ≈ 0.00045). A moving `rate_cv` therefore gives block-rate
  steps. Retriggers and releases are click-free; rate changes are not.
  Undocumented. A port may prefer to keep the fractional position.
- **drift: a live `seed` change jumps the output to the centre.** The seed change
  clears all state, including the tick schedule and the current value
  (`ms.py:2655-2666`). The next block starts with a tick from value 0
  (`ms.py:2712-2713`), so `cv` jumps by up to `depth` to the centre and glides
  from there. Measured: −0.105 → 0.0 at the seam. That contradicts the doc line
  "nothing ever jumps" (`docs/MODULES.md:4993`). Chaos also jumps on a seed
  change, but there the jump is documented and pinned by a test.

## Doc/code disagreements (spec follows the code)
- **shift_random: `probability` 1 is not "pure random".** The draw is
  `u < p` with u in [0, 1) (`ms.py:110-111`), so at 1 every recirculating bit is
  inverted. The result is a deterministic loop of 2 × `length` steps, and
  `tests/test_shift_random.py:114` pins exactly that. Several places still call 1
  a coin flip or pure random: `docs/MODULES.md:4783-4784` and `:4808`,
  `src/pysynthrack/modules/shift_random.py:12-14` and `:62`, and the UI comment
  at `src/pysynthrack/ui/app.py:3053`. The fully random point is 0.5. Measured
  (period 8 at `length` 4).
- **ad_envelope / adsr: the attack is a slope, not a duration from the current
  level.** In both modules the attack step is fixed at 1/(`attack`·fs)
  (`ms.py:803`, `:835`; `ms.py:429`, `:528`). A retrigger from level L therefore
  reaches the top in (1 − L)·`attack`. Measured: L 0.443 reached the peak in 245
  samples against the full 441. The docs disagree:
  - `docs/MODULES.md:4606` and `src/pysynthrack/modules/ad_envelope.py:37` say
    "from the current level to 1" in `attack`;
  - `src/pysynthrack/modules/adsr.py:9-10` and the renderer docstring
    `ms.py:385-386` say the attack ramps from the current level to 1 "over
    `attack` seconds".

  The ADSR table in MODULES.md ("from 0 to 1") is right. Release, by contrast,
  really is a fixed duration from any level.
- **drift: `rate_cv` is summed, not averaged.** This repeats
  `_flags/C0a-engine.md`. The module docstring
  (`src/pysynthrack/modules/drift.py:37`) and `docs/MODULES.md:5002` say a
  polyphonic source is averaged; the renderer uses the default summing collapse
  (`ms.py:2623`, `:2649`).

## Conventions Matthew should know
- **function_generator and slew rate CVs have no depth knob.**
  `function_generator.rate_cv` / `rise_cv` / `fall_cv` and `slew.rise_cv` /
  `fall_cv` are fixed at 1 octave per CV unit, and that is deliberate
  (`src/pysynthrack/modules/function_generator.py:86`). The house rule in
  `docs/MODULES.md` (CV-depth table, lines 91-140) and §3.4 of the engine
  chapter say every modulatable `*_cv` input has a depth knob, and neither lists
  these five as exceptions. Either list them in §3.4's "No depth knob" line or
  give the port depth parameters.
- **sample_hold fails on mismatched voice row counts.** When `in` and `trig` are
  both voice buffers with different row counts, the render errors
  (`ms.py:2316`, `:2554-2568`) and the engine silences everything. Measured both
  ways (4 vs 16 and 16 vs 4). Its `prob_cv` averages a mismatch instead
  (`ms.py:2570-2571`). This is an instance of the engine-wide mismatch issue in
  `_flags/C0a-engine.md`.
- **function_generator voice-path loop parking.** In `loop` mode a voice row
  that has never been triggered stays at 0, while the mono path free-runs
  (`ms.py:1263-1280`). This is documented as deliberate for CPU, so the spec
  keeps it, but a port with cheap per-voice cost might free-run every row
  instead.

## Minor / porter notes
- **shift_random: a seed change also resets the clock edge memory**
  (`ms.py:71-76`). If the clock is high at that moment, the next block's first
  sample counts as an edge, giving one extra step right after the re-roll.
  Measured. Undocumented; harmless.
- **lfo: an unknown `waveform` is not silent when unipolar.** It yields w = 0
  (`ms.py:1584-1585`), and the unipolar map turns that into a constant
  0.5·`depth` (`ms.py:1593-1596`). Bipolar gives 0. The oscillator outputs
  silence for an unknown shape.
- **adsr: editing `release` does not affect a release already in progress.** The
  slope is computed once at the falling edge (`ms.py:512`, `:664`). Spec
  documents this.
- **Seeded streams cannot be bit-matched without PCG64.** Every seeded module
  here (`lfo`, `noise`, `sample_hold`, `drift`, `chaos`, `shift_random`) draws
  from numpy's PCG64 `default_rng(seed)`. Seed 0 in `lfo` and `noise` uses
  numpy's global generator, which every seed-0 module shares, so its draw order
  depends on render order. The spec's contract is "deterministic per seed".
