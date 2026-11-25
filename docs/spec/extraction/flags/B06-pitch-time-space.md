# Flags — B06-pitch-time-space

Paths are relative to the repo clone (HEAD 486bbe9). "Measured" means I drove
the reference renderer offline (44.1 kHz, 512-frame blocks) to confirm it.

## Doc / code disagreements (spec follows the code)

- **Resampler latency is not "half the window".** `docs/MODULES.md:2322` and `:2350`, and the docstrings at `src/pysynthrack/modules/resampler.py:28` and `:141`, all say the latency is half the window (~100 ms at 200 ms). The code starts the read head ⌊W/2⌋ behind the newest sample of the *written* block (`audio/renderers/pitch_time.py:652-655`, dry tap `:832-833`), so the latency is ⌊W/2⌋ − block length: 3898 samples (88 ms) at the defaults. It also depends on the block size. Pinned this way by `tests/test_resampler.py:557` and `:574`.
- **Pitch-shifter latency is about two grains, not one.** `docs/MODULES.md:2466` says "about one grain"; the module docstring (`modules/pitch_shifter.py:32-33`) says "one to two grains". Measured: 4608 samples (2.1 grains) at the defaults, and always a whole number of blocks (20 ms grain → 1536, 100 ms → 7680, +12 st → 3584, −12 st → 6656). The spec gives the measured rule.
- **Harmony wording.** `docs/MODULES.md:2454` says `harmony` is "on top of `semitones`". In the code the harmony interval is measured from the input (`pitch_time.py:1298`: `harmony + cv`, no `semitones`). The doc's own example (+4 and +7 = a major triad) matches the code, so only the wording is off.
- **Reverb CVs are summed over voice rows, not averaged.** The docstring says "summed additively and block-meaned" (`modules/reverb.py:85`), which reads as a sum of CV and knob. In the code a voice-buffer CV is also summed across its rows, by the house collapse (`audio/renderers/reverb_delay.py:80-88`, default `collapse`). The delay, pitch shifter, resampler and granular all *average* their shared CVs instead. The spec says "summed"; a port may want to average.

## Apparent bugs (measured unless noted)

- **Pitch shifter: the dry goes out of alignment after any shift change.** The dry-tap delay is `iw − rp / r` (`audio/numpy_backend.py:1154-1168`). It uses absolute counters, so it is only right while r has been constant since the engine started. Used at `pitch_time.py:1320` and `:1621`, clamped at `numpy_backend.py:1148`. Measured with `mix` 0: going from 0 to +7 st after 3 s put the dry 19239 samples late (0.44 s, the clamp); going back to 0 st put it at 0 (undelayed) while the wet was still about 4608 late. Any `pitch_cv` movement (vibrato) makes the dry jump block to block. So a partial `mix` slaps back or garbles once the pitch has moved. Tests only cover a constant shift (`tests/test_pitch_shifter.py:237`).
- **Resampler: one NaN on `pitch_cv` is fatal.** There is no guard on the per-sample pitch path (`pitch_time.py:689-691`, `:728-730`). The read-head state becomes NaN (`:913`), and every later block is NaN until a reset (layout change, or the module re-added). Measured: one NaN sample, then 100 % NaN output.
- **Delay: one NaN on `time_cv` poisons the line for good.** The value is clamped but not scrubbed (`audio/renderers/reverb_delay.py:546`, `:563`). The damping state goes NaN, the whole line fills with NaN, and from one `time` later the output is NaN indefinitely, at any `feedback` (0 included) and any `mix` (0 too, since 0 · NaN = NaN). Measured. A NaN *audio* sample takes the same path (not measured).
- **Tape: polyphonic hiss sums coherently.** The same hiss samples are added to every row, idle rows included (`pitch_time.py:2163-2164`). A summing sink therefore plays hiss N times louder than a mono input gets (+24 dB for 16 rows, +12 dB for 4), and idle rows are never silent. Measured: identical rows. Two independent tracks are only used in stereo mode.
- **Tape: `mix` = 0 drops the latency.** At `mix` ≤ 0 the input is returned undelayed (`pitch_time.py:1966-1967`). Any `mix` > 0 delays the dry by 10 ms (+16 samples with `sat`) (`:1982`, `:2196-2199`). Moving `mix` off 0 is a 441-sample jump. Measured. Leaving or entering the neutral state does the same.
- **Tape: stale replay after a neutral or dry spell.** While neutral or at `mix` 0 the tape returns early without advancing its state (`pitch_time.py:1966-1969`). On re-engaging, its first ~10 ms are the audio that was in the line when it went quiet. Measured: correlation 1.00 with the stale audio, 0.06 with the current audio.
- **Tape: restart gaps.** Several changes rebuild the state from rest, giving about 10 ms of silence (`pitch_time.py:2003-2004`):
  - `sat` crossing between 0 and > 0, because the latency compensation changes (`:1982`). Measured: 443 zero samples.
  - raising `stop_time` / `start_time` above their running maximum while `stop` is cabled (`:1997-2002`);
  - cabling or uncabling `stop`.
- **Tape: the head-bump shelf resets while `bump` moves.** The shelf memory is zeroed on every block whose `bump` differs from the last (`pitch_time.py:2188-2190`), so dragging the knob can click. Not measured.
- **Granular: a negative `seed` crashes the render once a spray is on.** The seed is passed to the generator as is (`pitch_time.py:168`, `:255`), and it rejects negative values (ValueError, measured). The UI only offers 0…999999, so it takes a hand-edited file.
- **Resampler: zero-frame call on the mono path.** With 0 frames the core returns a bare array (`pitch_time.py:671-672`), and the mono caller calls `.items()` on it (`:515`): AttributeError, measured. Probably unreachable in normal running.

## Worth knowing

- **Gate-threshold and collapse deviations in the resampler's `brake`.** The gate reads high at ≥ 0.5, not > 0.5 (`pitch_time.py:743`). A voice buffer collapses to its highest row, not the house sum (`:481-482`). The spec states both.
- **Granular NaN CV.** A NaN `position_cv` sample reads as position 0, an artefact of the clamp (`pitch_time.py:290-291`), not "no modulation". Harmless, but it is not the engine's block-mean rule.
- **Granular rebuild restarts the random stream.** A change of `buffer`, sample rate or block size drops the grains in flight and resets the grain index to 0 (`pitch_time.py:196-211`), so the cloud does not continue the same sequence. The ring size also depends on the block length (`:177`).
- **Pitch shifter and resampler latencies depend on block size**, so their timing is not block-size independent, unlike the rest of this batch.
- **Tape noise is seeded from the module id** (`pitch_time.py:2021-2023`). The same id gives the same hiss, flutter and drift every render; two tape modules (or a renumbered patch) sound different.
