# Flags — B08-eq-dynamics

Paths are relative to the repo root. "Measured" = reproduced with a scratch script (outside the
clone, bytecode writes off, dearpygui stubbed where the UI was probed) against the read-only clone
at HEAD 486bbe9.

## Apparent bugs
- **limiter — a NaN input sample poisons the output backwards to the start of its block, then
  for good.** The neutral test `absb.max() <= ceiling` is False for NaN
  (`src/pysynthrack/audio/renderers/dynamics.py:296`). The reversed running minimum of the
  lookahead (`dynamics.py:311-313`) then carries the NaN to every earlier sample in the buffer,
  and the release state turns NaN permanently (`dynamics.py:323-326`). Measured, NaN at input
  sample 3000 (latency 220): output NaN from sample 2560 at block 512, from 2944 at block 64,
  and from sample 0 at block 4096. That breaks block-size independence (engine §8.4), and
  downstream modules get NaN. An inf sample is benign (one NaN output sample, 0 × inf, then
  recovery).
- **noise_gate — one NaN on the key freezes the gate permanently.** In the follower update
  (`dynamics.py:508`), `a > env` is False for NaN and `env + det_rel·(a − env)` stays NaN, so the
  level is NaN from then on. `hot`/`quiet` are then always False (`:511-512`), and the gate stays
  open or closed, whichever it was, until the row count changes. Measured: after a NaN inside a
  burst, `open` stays 1 through 15 000 samples of silence. Only that one audio sample is non-finite.

## Doc / code disagreements
- **crossover (and siblings) — a voice-buffer CV is summed, not averaged.** The docstring says
  "A voice-aware `freq_cv` is averaged to a single macro sweep"
  (`src/pysynthrack/modules/crossover.py:29-31`; also the comment at
  `src/pysynthrack/audio/renderers/eq_filter.py:422-428`). The read at `eq_filter.py:430` uses
  `_input_buffer`'s default collapse, which **sums** the rows
  (`src/pysynthrack/audio/renderers/_shared.py:44-50`) before the mean. Measured: two rows at 0.5
  give the same render as a mono 1.0, so one octave instead of half an octave. The same sum
  applies to `sweep_eq.freq_cv` (`eq_filter.py:986`), all twelve `motion_eq` CVs
  (`:902-934`), `vowel.vowel_cv` / `formant_cv` (`:1397`, `:1427`) and
  `compressor.threshold_cv` (`dynamics.py:93`, which the engine chapter already lists as summed).
  The sibling `tilt_eq.tilt_cv` and `loudness.level_cv` read the rows uncollapsed and **average**
  them (`eq_filter.py:1105-1113`, `:1207-1214`), as their docs say. The specs follow the code;
  Matthew may want one rule for the whole "macro sweep" family (the mean is the only one that
  makes sense for a pitch-like bus, engine §5.4).
- **crossover — "low + high reconstructs the input (sample-accurate, modulo the group delay)"**
  (`src/pysynthrack/modules/crossover.py:33-36`). The LR4 sum is a 2nd-order allpass: flat
  magnitude (measured to 6.5e-14) but the phase falls through −180° at the corner, so it is not a
  delayed copy of the waveform (the impulse response of the sum starts 0.82, −0.33, −0.26 …).
  `docs/MODULES.md:1987-1988` ("reconstruct the input") is fine for level. The tests check RMS only
  (`tests/test_crossover.py:108-134`).
- **vowel — `mix` has no range in the UI.** The comment says "`mix` rides the generic slider"
  (`src/pysynthrack/ui/app.py:3729-3730`), but the generic numeric branch has no `mix` case, so it
  falls to a bare drag field with no min, max or format (`app.py:4734-4741`). Measured: the widget
  call is `add_drag_float(label='mix')`. The engine clamps to 0…1 (`eq_filter.py:1373`), so it
  only looks wrong; every other `mix` in the batch gets a 0…1 slider.
- **vowel — depth ranges.** `docs/MODULES.md:2122` and `:2125` give `cv_depth` and
  `formant_cv_depth` as 0 … 4 (the UI range); the engine accepts −10…10 (`eq_filter.py:1393`,
  `:1431`), so a negative depth in a file inverts the CV. The spec gives both.
- **limiter — latency formula.** `docs/MODULES.md:2913` says `round(lookahead_ms · sr / 1000)`;
  the code uses Python's round-half-to-even (`dynamics.py:247`), and the default 5 ms at 44.1 kHz
  is exactly 220.5 samples, so the latency is 220. A port using half-away-from-zero (C++
  `std::round`) would get 221. The tests use the same expression (`tests/test_limiter.py:39-40`).

## Minor quirks (documented in the specs; Matthew to decide)
- **motion_eq — the ±24 dB gain clamp only applies while that band's gain CV is cabled**
  (`eq_filter.py:918-921`). So `gain_cv_depth` 0 is not "identical to unpatched" (engine §3.4) for
  a static gain beyond ±24. Measured: `band1_gain` 30 renders +30.0 dB unpatched and +24.0 dB with
  a 0 V CV at depth 0. Such a gain can only be typed or written in a file; `parametric_eq` and
  `sweep_eq` never clamp gain (`eq_filter.py:647-671`).
- **Neutral short-circuits pause the module's state.** `compressor` (ratio 1, gain 0, mix 1:
  `dynamics.py:80-82`), `noise_gate` (threshold ≤ −80: `:375-377`) and `transient_shaper` (attack
  = sustain = 0: `:609-610`) return the input without advancing their detectors. Leaving neutral
  resumes from stale values: a compressor switched to ratio 1 mid-squash comes back still reducing
  and releases from there. Harmless, but a port that keeps the detector running would differ at
  that transition.
- **limiter — moving `lookahead` while running clears the delay line** (`dynamics.py:279-283`):
  every new L gives L samples of silence and loses the audio in flight, a click or gap per slider
  step. A row-count change does the same.
- **Unpatched `in` handling differs across the batch.** `vowel` discards its filter memory when
  `in` is unpatched or `mix` ≤ 0 (`eq_filter.py:1362-1376`). Every other module here returns
  silence and keeps its memory, so a re-patch first plays out the stale state.
- **Non-finite audio is never scrubbed.** In every IIR EQ here, the compressor (RMS average and
  reduction, `dynamics.py:178-208`) and the transient shaper (followers, `:660-663`), one NaN/inf
  sample leaves the output NaN until a reset (layout change or module re-created). Sweep EQ stays
  NaN even at `mix` 0 (0 × NaN). The behaviour matches `delay`/`octaver`, flagged by other
  batches; listed here for completeness.
- **Engine ranges are wider than the widgets'.** Unclamped in the engine: compressor `threshold`,
  `gain`, the top of `ratio`; limiter `ceiling` (above 0 dBFS the "can't clip" promise only holds
  relative to it, and the bus still clips) and `lookahead`; `parametric_eq` / `sweep_eq` / static
  `motion_eq` gains; transient-shaper `attack`/`sustain` (|x| > 1 goes past ±12 dB). None of this
  batch's widgets sets `clamped=True` (only three widgets in `app.py` do), so in Dear PyGui a
  value typed with Ctrl+click can exceed the slider range. The specs give the UI and engine
  ranges separately.

## For the engine chapter
- §3.5's list of tighter block-rate exponent clips should include `vowel`'s formant shift:
  `formant/12 + depth · mean cv` is clipped to ±4 octaves before the power
  (`eq_filter.py:1228`, `:1432-1433`).
- §5.4 examples: `crossover`, `sweep_eq`, `motion_eq`, `vowel` block-rate CVs are summed (house
  collapse); `tilt_eq.tilt_cv` and `loudness.level_cv` are averaged (rows and block together).
