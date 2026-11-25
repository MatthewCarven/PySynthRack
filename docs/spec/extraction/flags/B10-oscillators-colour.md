# Flags — B10-oscillators-colour

Paths are relative to the repo root (HEAD 486bbe9). "Measured" = reproduced with a scratch script
against the read-only clone.

## Apparent bugs
- **oscillator — one non-finite `freq_cv` sample poisons the phase for good.** The per-sample
  frequency is not scrubbed (`src/pysynthrack/audio/renderers/oscillators.py:611`, `:672`) and the
  phase is a carried running sum (`:1331-1376`), so a single NaN/inf makes every later sample NaN.
  Mono: stays NaN even after `freq_cv` is unpatched (the constant engine re-anchors from the NaN
  phase, `:1414`). Voice path: that row stays NaN until the row count changes. Measured; the
  output bus then scrubs it to silence. Every block-mean CV elsewhere reads non-finite as 0.
- **oscillator — mismatched voice row counts raise.** A voice-buffer `freq_cv` with a voice-buffer
  `amp_cv`/`pw_cv` of another row count (or `amp_cv` vs `pw_cv` on the mono path) fails to broadcast
  (`src/pysynthrack/audio/renderers/oscillators.py:622-628`, `:681-691`), which silences the engine
  until the next compile. Measured (16-row + 4-row). Same class as the engine chapter's `vca` flag;
  `fm_op`/`ring_mod`/`freq_shifter` sum the odd one to mono instead.
- **fm_op — non-finite inputs stick.** `pitch_cv` is not scrubbed and the per-row phase is carried
  as `(ph0 + csum) % 1` (`src/pysynthrack/audio/renderers/oscillators.py:769-777`): one NaN/inf
  sample makes that row NaN forever (measured). With `feedback` > 0 a NaN `pm`/`index_cv` sample
  enters the feedback memory (`:805-812`) and also sticks (measured).
- **supersaw — a non-finite `freq_cv` sample sticks.** Same class as the oscillator: the phases are
  carried as `(phases0 + cumsum(inc)) % 1` with no scrub (`src/pysynthrack/audio/renderers/oscillators.py:278-286`);
  one NaN/inf leaves the row NaN until its row count changes (measured).
- **wavetable_morph — a NaN on `freq_cv` crashes the render.** The band index is computed from the
  block's max increment with Python `max` (which hands back the NaN) and then `int()`
  (`src/pysynthrack/audio/renderers/oscillators.py:515`, `:528-535`): `ValueError: cannot convert
  float NaN to integer` (measured), so the engine goes silent until the next compile. An inf instead
  leaves that row's phase NaN for good (`:514-516`, measured).
- **distortion / waveshaper — a voice-buffer CV into a mono `in` (or any row mismatch) raises.** The
  per-sample drive/fold is `broadcast_to(in.shape)` (`src/pysynthrack/audio/renderers/colour.py:620-622`,
  `:723-725`), which fails for a 16-row `drive_cv`/`fold_cv` on a mono signal (measured, both), so the
  engine goes silent until the next compile. Other effects sum or average a voice CV in that case.
- **distortion / waveshaper (and freq_shifter) — leaving `mix` = 0 glitches.** The bypass returns
  before any state is touched (`colour.py:592-594`, `:697-699`), so raising `mix` again resumes the oversampler FIRs and
  the dry delay from whatever they held when `mix` last left 0, and the output also jumps from 0 to
  16 samples of latency. Automating `mix` through 0 clicks. Measured: a loud sine at mix 1, ten
  silent blocks at mix 0, then mix 1 on silence → a 0.55 burst of the old sine in the first 16 samples.
  `freq_shifter` bypasses the same way (`colour.py:470-472`): its 127-sample delay lines resume stale.
- **ring_mod / freq_shifter — a non-finite CV sample sticks.** `freq_cv` (internal carrier) and
  `shift_cv` feed carried phases with no scrub (`src/pysynthrack/audio/renderers/colour.py:429-434`,
  `:490-497`, `:539-543`; `np.clip` passes NaN); one NaN leaves the output NaN for good (measured).
- **octaver — one non-finite input sample silences the subs for good.** |NaN| enters the envelope
  follower's carried level (`src/pysynthrack/audio/renderers/colour.py:825-839`) and the tone filter;
  with a sub up the output stays NaN (measured). No scrub on the input.

## Doc/code disagreements and inconsistencies (code followed)
- **oscillator — wavetable shapes are not in phase with their siblings.** `saw_wt` is a falling ramp
  (polarity inverted vs `saw`/`saw_blep`) and `triangle_wt` is in sine phase (0 rising at phase 0),
  while `triangle`/`triangle_blep` start at −1 (`src/pysynthrack/audio/renderers/_waveshapes.py:195-210`
  vs `:83-94`). Measured. Inaudible alone, but switching flavour flips/shifts the wave and mixing
  `saw` with `saw_wt` partly cancels. Docs present the three flavours as the same shapes.
- **oscillator — test docstring is stale on the `_wt` band.** `tests/test_oscillator_block_exact.py:19-20`
  says the band is "still the max across voices"; since the per-voice change it is each row's own
  band (`_waveshapes.py:219-289`, `docs/MODULES.md:627-635`).
- **fm_op — a negative `index` is floored only when `index_cv` is patched.** With `index_cv` unpatched
  (or depth 0) the raw `index` is used, so a hand-edited negative value inverts `pm`; patched, the
  sum is floored at 0 (`oscillators.py:785-794`). The UI cannot go below 0, so this only bites
  hand-edited patches.
- **wavetable_morph — band choice is per block, not "exactly like the oscillator's `_wt`".** The band
  comes from each row's largest increment in the block (`src/pysynthrack/audio/renderers/oscillators.py:509-535`);
  the oscillator picks per sample and per voice since its block-exactness fix. A block straddling a
  note change plays the lower note on the higher note's band, so a sequence renders differently at
  different block sizes. `docs/MODULES.md:1910-1912` and the renderer docstring (`:459-461`, "the
  `_waveshape_wt` rule") describe the old shared rule.
- **wavetable_morph — a voice-buffer `position_cv` on a mono stack reads row 0 only**
  (`oscillators.py:518-524`), where `supersaw.detune_cv` averages all rows in the same situation
  (`oscillators.py:240-243`); measured. A row-count mismatch on a voiced stack gives the missing rows
  the source's row 0. Docs only say "per block per voice".
- **organ — the key click ignores `level`.** Clicks are added after the partials' `level` scaling
  (`src/pysynthrack/audio/renderers/oscillators.py:955`, `:1082-1105`); percussion is scaled by it
  (`:1125`). Measured: `level` 0, `click` 1 still peaks at 0.30. The module docstring says `level`
  is the output level; probably unintended.
- **organ — unpatching `gate` throws away the scanner clock.** With no gate cable all state is popped
  (`oscillators.py:915-920`), so on re-patching the scanner restarts from tap 0 and the phases from 0,
  against the "motor never stops / two organs render identically however switched on" contract
  (`src/pysynthrack/modules/organ.py:86-91`; `docs/MODULES.md:1843-1849`).
- **distortion — `hard` is not normalised and not the identity at low drive.** The curve is
  `clip(d·u, −1, 1)` (`src/pysynthrack/audio/renderers/_shared.py:379-380`), so below drive 1 it is a
  plain gain of d (drive 0.1 → peak 0.1, measured). `docs/MODULES.md:3141-3142` and the curve's
  docstring (`_shared.py:363-371`) say all three curves map full scale to full scale and tend to the
  identity as drive → 0 — true for soft and tube only. Spec follows the code.
- **bitcrusher / vinyl — "global/absolute sample index" is the module's own count.** Docs say the
  decimation grid uses "the global sample index" (`docs/MODULES.md:3394-3398`) and vinyl's noise is
  drawn "per absolute-sample window" (`docs/MODULES.md:3568-3569`). Both count from the module's own
  state creation (`colour.py:271-318`, `:78-88`), and the bitcrusher's count pauses while it is
  neutral or at `mix` 0. Observable only as hold/tick alignment; the spec says module-relative.

## Porter notes
- **fm_op is not bit-exact across block sizes** (pinned only to < 1e-6,
  `tests/test_fm_op.py:371-384`): its phase is wrapped at every block end
  (`oscillators.py:775-777`), the scheme the oscillator dropped. The house invariant asks for exact;
  the oscillator's carried-phase engine is the model if the port wants it.
- **supersaw is not bit-exact across block sizes.** Its phases are re-wrapped every block
  (`oscillators.py:271-286`); 64 vs 1000 differ by one float ulp from ~2 s in (measured 10 s,
  constant pitch and held CV). The tests pin only 4096 samples (`tests/test_supersaw.py:239-264`).
  The oscillator's origin-plus-count / carried-sum engine would make it exact.
- **wavetable_morph** shares supersaw's per-block phase wrap (`oscillators.py:504-516`): 64 vs 1000
  differ by one ulp from ~1.8 s in (measured, constant pitch). Its `file` path is read raw on the
  audio thread and failures are cached for the engine's life (`:414-441`, `:477-479`) — already in
  the C0a engine flags.
- **distortion / waveshaper** do not scrub non-finite input or CV: NaN flushes out of the FIRs in a
  few dozen samples but sticks in the tone filter and DC blockers (`colour.py:632-640`, `:735-736`;
  measured for tone 2000 and tube). The port may want the engine's "non-finite → 0" rule here.
