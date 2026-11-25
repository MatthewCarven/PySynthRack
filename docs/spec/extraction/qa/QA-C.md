# QA-C — independent review: 33 module files + engine amendments

Scope: `vca mixer combiner cv_combiner matrix_mixer mid_side autopan constant
cv_scale cv_offset cv_math cv_to_audio audio_to_cv cv_to_frequency logic schmitt
quantizer crossover parametric_eq sweep_eq motion_eq tilt_eq loudness vowel
compressor limiter noise_gate transient_shaper euclidean burst bernoulli_gate
clock_divider filter`, plus the engine-chapter amendments in the brief and the
two the coordinator added (`filter` voice wording, §6.1 block-length exceptions).

Method: read every file against its module class, renderer, `ui/app.py` and tests.
Numbers were checked with probe scripts run from `/tmp/qa_c` (outside the clone):
a harness that feeds arbitrary buffers into any renderer input; a stubbed Dear
PyGui that records the widgets each node creates (ranges, formats, labels); and
two sweeps over every module (how a two-row voice buffer on each `cv` input
collapses, and which input pairs fail on a 16-row vs 4-row mismatch).
`check_spec.py` on all 33: **33/33 OK** after the edits.

## Files changed
- `filter.md` — "16-slot" / "16 independent filters" → N voice rows (engine §5); new rule stated: a CV whose row count differs from `in`'s (or is mono or one row) is averaged over rows and block and shared, never an error; `0.45·sample-rate` → `0.45·fs`; depth ranges now say "engine unclamped"; test-invariant wording.
- `vca.md` — mismatch bullet condensed to pointers (§6.8, §5.4); "reproduced at HEAD … evidence in the B07 flags file" process note removed; technique line made neutral.
- `mid_side.md` — **width_cv non-finite corrected**: only NaN gives NaN output; ±inf pins w at 2 / 0. Dropped an implementation-only invariant (coefficients rebuilt only on a corner change).
- `constant.md` — 32-bit precision aside removed (engine chapter covers buffer precision).
- `cv_math.md` — "32-bit float arithmetic" → "exact: the operation on the input samples, rounded once" (Behaviour and Reconstruction).
- `cv_to_frequency.md` — **unknown-waveform rule corrected**: it is the oscillator's suffix rule (`sine_blep` plays a sine, `saw_xyz` a naive saw); only an unknown shape name is silent. "Switching engines is seamless" → patching/unpatching `cv` is seamless.
- `bernoulli_gate.md` — **non-finite p corrected**: NaN → 0, but +inf → 1 and −inf → 0.
- `matrix_mixer.md` — a NaN gain (hand-edited file) reads as −1, added.
- `autopan.md` — square glide caveat: a clocked rate ≥ 50 Hz gives K = 1 (the "10 ms at every rate" claim fails there); "same routine phaser and flanger use" → behaves exactly like theirs.
- `audio_to_cv.md` — "block-size exact" aligned with the tests: bit-exact in practice, tests allow 1e-6.
- `euclidean.md`, `burst.md` — depth-0 neutrality qualified: holds for finite CVs; a non-finite CV still raises (0 × NaN).
- `vowel.md` — performance note ("cost rises with the modulation rate") removed.
- `limiter.md` — NaN onset made precise: output turns NaN from the first sample of the block in which the NaN enters `in` (L plus up to one block ahead of its delayed position).
- `compressor.md` — the key is `sidechain` when patched, else `in`; a NaN in `in` alone, with an external key, spoils only that sample (probed).
- `engine-and-conventions.md` — §2.1, §3.4, §3.5, §5.4, §6.1 and the reconstruction notes (below).

## Engine amendments
1. **§3.5 vowel ±4 octaves — applied.** `eq_filter.py:1228` (`_VOWEL_SHIFT_OCT_LIMIT = 4.0`), used at `:1432-1433`. Also added `cv_recorder` speed ±4 (`sequencing.py:1454`, `:1563`), found while checking the list.
2. **§5.4 — applied, extended.**
   - `cv_math` truncate-to-smaller (`cv_routing.py:688-692`) added.
   - Failing pairs verified by probe and listed: `vca`, `matrix_mixer` (inputs meeting in a column, or an input with that column's CV), `oscillator` (any two of `freq_cv`/`amp_cv`/`pw_cv`), `supersaw` and `wavetable_morph` (`freq_cv` × `amp_cv`), `distortion`, `waveshaper`, `sample_hold` (`in` × `trig`). A one-row buffer is shared like mono, except `sample_hold` fails on it, and `distortion`/`waveshaper` fail on a one-row `in` against a wider CV.
   - Sum / mean / loudest-row classified for all 116 renderer `cv` inputs by probe. The writers' list was right (`crossover`, `sweep_eq`, `motion_eq`, `vowel`, `drift.rate_cv` sum; `tilt_eq`, `loudness` average).
   - Mean, always: `autopan.pan_cv`, `bitcrusher`, `clock`, `cv_recorder.speed_cv`, `freeze`, `granular`, `loudness`, `tilt_eq`, stereo speakers. Mean only when not readable per row: `filter` CVs, `delay.time_cv`, `pitch_shifter`/`resampler` `pitch_cv`, `supersaw.detune_cv`, `sample_hold.prob_cv`, compressor/gate `sidechain`. `kick_drum.pitch_cv` takes the loudest row, like `vel`.
3. **§3.4 — applied.** `function_generator` `rate_cv`/`rise_cv`/`fall_cv` and `slew` `rise_cv`/`fall_cv` have no depth param (`modules/function_generator.py:191-196`, `modules/slew.py:113-115`): fixed 1 octave of rate per unit. `bernoulli_gate.p_cv` is 1:1 (`clockwork.py:591-592`). Also added `mid_side.width_cv` (1:1) and the `matrix_mixer` column CVs (amplitude).
4. **§2.1 media — applied as a per-module statement.**
   - `sampler`: silent, named once in the status bar, not retried while the resolved path is unchanged (`physical.py:380-389`, `numpy_backend.py:1938-1946`).
   - `convolver`: keeps the previous IR or a unit impulse, reports nothing, reloads almost every block (`spectral.py:231-253`; `media_load_failures` needs `loaded_path`, `_media.py:135-136`).
   - `file_player`: console only, or "Skipped unreadable …" with a queue (`_media.py:117-119`, `app.py:5426-5430`).
5. **Rounding note — applied** (chapter reconstruction notes). The note says "where it rounds", not "everywhere": about 79 sites use half-to-even (`int(round(…))`, `np.rint`), but some quantities are floored, ceiled or rounded half-up. Examples: `resampler` window `int(...)` at `pitch_time.py:602`, `granular` onsets `floor`, `cv_recorder` speed `floor(x + 0.5)` at `sequencing.py:1564`. Their module files already show those formulas.
6. **(coordinator) §6.1 — applied after verifying.**
   - Restart on a block-length change: `convolver` (`spectral.py:256-271`), `tape` (the line length includes `frames`, `pitch_time.py:1979`, cleared at `:2004`), `bowed`/`wind` (`physical.py:1064`, `:1297`).
   - `granular` keeps its history but drops grains in flight and restarts the scheduler (`pitch_time.py:176-210`).
   - `pitch_shifter`/`resampler` latencies depend on the block length.
   - **Correction to the B09 flag:** an offline render does *not* produce a short final block. `cli.py:184-190` renders full blocks and trims afterwards, so in the reference this bites only when Start applies a new buffer size. The text says so.
7. **(coordinator) `filter` row mismatches** — checked: never fails. A CV whose row count differs from `in`'s is averaged over its rows and the block (`eq_filter.py:259-270`; the shared path's `_finite_mean` at `:281-286` and `:334-341`). Probed: 16-row `in` + 4-row CV equals a mono CV at the 4-row mean.

## Accuracy sample (claim → code → fixed?)
**matrix_mixer**
- soft ceiling: identity ≤ 0.95, then 0.95 + 0.05·tanh(…), ±inf → ±1, NaN passes → `cv_routing.py:87-95` → OK
- unfed column: exact mono zeros, CV ignored → `:79-81` → OK
- gains clamp ±1, non-numeric → 0 → `:70-74` → OK; NaN → −1 was missing → **added**
- mismatched rows meeting in a column fail → probe → OK
- grid: drag −1…1, 0.01, `%.2f`, `in1`/`out1` labels, not wheel-registered → UI probe + `app.py:5606-5635` → OK
- identity bit-exact ≤ 0.95 → OK

**autopan**
- rate 0.01…20, cv_depth engine ±16 / UI 0…4 → `:832-837` + UI → OK
- pan_cv: per-sample row mean, non-finite → 0 → `:898-906` → OK
- rate_cv: row sum, block mean, ±64 → `:850-853` → OK
- lock at the second edge; `division` edit waits for an interval change → `modfx.py:620-660` → OK
- square K = max(1, 1/(2f·0.01)) → `:887` → OK; "10 ms at every rate" fails at clocked f ≥ 50 Hz → **qualified**
- laws and balance formulas → `:929-945` → OK
- non-numeric/non-finite param → default → `:822-829` → OK

**cv_math**
- 4- vs 2-row operands → 2 rows → probe → OK
- any voiced operand makes every output voiced → `:702-708` → OK
- NaN propagates through min/max → OK
- both unpatched → mono zeros → OK
- per-output CV meters → UI probe → OK
- "32-bit arithmetic" → implementation detail → **trimmed**

**cv_to_frequency**
- log anchors floored at 1e-6 → `:451-453` → OK
- negative curve on min(−cv, 1) → `:484-487` → OK
- first-sample phase (0 unpatched, one increment patched) → probe → OK
- unknown waveform silent → only an unknown shape name is; known shape + unknown suffix plays naive (probe) → **fixed**
- layout change restarts phases → `oscillators.py:1461-1465`, `cv_routing.py:507-509` → OK
- UI 20…20000, `freq` has no format → OK
- negative linear frequency runs backwards → probe → OK
- NaN poisons the phase → OK

**quantizer**
- table −60…+60 st → `sequencing.py:862-864` → OK
- ties go low (1.5 → 1, −1.5 → −2) → probe → OK
- hysteresis rule (0.54 holds, 0.56 switches at 10 ct) → probe → OK
- `changed` = 220 samples → probe → OK
- NaN → top note, ±inf → ends → probe → OK
- custom ticks are intervals above the root (C+G at root D → D, A) → probe → OK
- gate summed; re-prime on a row-count change → OK

**vowel**
- all 25 formant-table rows match `modules/vowel.py` FORMANTS → script → OK
- clamps: gain −12…24, resonance 0.25…4, depths ±10, formant ±24, f 50…8000 → `:1371-1432` → OK
- shift clip ±4 → OK
- mix ≤ 0 returns the input and drops memory → `:1374-1376` → OK
- vowel_cv/formant_cv summed → probe → OK
- sample mode 0.02-step half-even with clamped step count → `:1290-1294` → OK
- `mix` UI unbounded → UI probe → OK

**motion_eq**
- ±24 gain clamp only while that band's gain CV is cabled → `eq_filter.py:913-921` → OK
- all 12 CVs summed → probe → OK
- freq 20…0.45·fs, Q 0.1…20 after CV → `_peq_coeffs` → OK
- UI gain_cv_depth 0…18 dB/unit, q_cv_depth "dbl/unit" 0…4 → OK
- unpatched ≡ parametric_eq (same cascade) → OK

**compressor**
- knee law and the four check values → `dynamics.py:43-52`, hand-computed → OK
- sidechain alignment rules → `:110-127` → OK
- ratio < 1 → 1, knee < 0 → 0 → `:149-152` → OK
- unknown detector → peak → OK
- exact neutral short-circuit → `:80-82` → OK
- gr = g − 1 → OK
- NaN key wording → **clarified** (probed)

**limiter**
- L = round-half-even(lookahead·fs/1000), 220/44/441 → `:247` → OK
- ramp A[n] = min_j (t[n+j] + j/L) → `:311-313` (algebra checked) → OK
- instant-attack release → `:321-323` → OK
- hard wall → `:328-330` → OK
- lookahead change clears the line → `:279-283` → OK
- UI ranges → OK
- NaN onset wording → **made precise**

**noise_gate**
- threshold ≤ −80 bypass, open = 1 → `:372-377` → OK
- closes on the H-th quiet sample, H = max(1, round(hold·fs/1000)) → loop `:506-518` → OK
- detector: instant attack, 10 ms release → OK
- range ≤ −80 → gain 0 → OK
- sidechain alignment → OK
- NaN freezes the gate → OK
- UI ranges → OK

**clock_divider**
- 44.1 kHz lengths on the default clock (div2 5512, div4 11025, div8 22050, divn 8269, mult 1378; first edge mirrors for 2757) → probe → OK
- 0.3-swung clock keeps those lengths → probe → OK
- reset cancels scheduled gates, keeps intervals → `:497-501` → OK
- clamps and non-numeric fallbacks → `:343-353` → OK
- mult drops gates not yet started at the next edge → `:506` → OK

**euclidean**
- pattern formula; E(5,8) = 10101101; E(3,8) rot 1 = 00100101 → hand-computed from `euclidean_pattern` → OK
- first hit mirrors (2757), later hits 2756 → probe → OK
- raw `fills` knob before CV → `:101` → OK
- `steps` change keeps the counter → OK
- depth-0 neutrality ignores the NaN raise → **qualified**

**bernoulli_gate**
- toggle at p = 1 starts on B → `:567`, `:594-596` → OK
- seed change resets output to A and clears the edge → OK
- non-finite p → 0 → only NaN; +inf → 1 (probe) → **fixed**

**burst**
- schedule examples (5512/11025; spread ±1 starts) → hand-computed → OK
- clocked: first gate on an edge at or after the trigger, same sample counts → `:180-217` → OK
- clamps → OK

**mid_side**
- side_hp ≤ 0 off, else 20…500 → OK
- single input = mid → OK
- width_cv non-finite → NaN only; ±inf pins w (probe) → **fixed**

**crossover / tilt_eq / loudness**
- crossover −0.52 dB at 500 Hz, −24.8 dB at 2 kHz, −79.5 dB at 3.3 oct → freqz on the reference coefficients → OK
- tilt +6 → +6.00 / −6.00 / 0.00 dB → OK
- loudness level 0.5 shelves +6 / +3.5 dB → OK
- tilt/loudness CVs averaged → probe → OK

**filter**
- 16-slot wording → **fixed**
- CV mismatch averages → probe → **added**

## New bugs in the Python (not spec errors)
- **matrix_mixer: a NaN gain reads as −1** (full phase-flipped gain), while a non-numeric gain reads as 0. Python's `max(-1.0, nan)` returns −1.0 (`src/pysynthrack/audio/renderers/cv_routing.py:70-74`). Only a hand-edited file can hold NaN. Low impact.
- **mid_side: a NaN `width` reads as 0** (dual mono), while a non-numeric one reads as the default 1 (`cv_routing.py:973-977`). Same min/max NaN pattern; hand-edit only.
- **Flags-file error (not code):** `_flags/B09-modfx-spectral.md` says the convolver's block-size reset "bites … on an offline render's final block". The CLI renders whole blocks and trims afterwards (`src/pysynthrack/cli.py:184-190`), so it does not.

Already flagged elsewhere, re-confirmed here, not counted as new:
- convolver failures go unreported (B09);
- sample_hold `in` × `trig` mismatch (B05; a one-row `trig` against a wider `in` fails too);
- the vca / matrix_mixer mismatch (B07);
- the cv_to_frequency NaN phase (B07);
- the autopan `division` quirk (B07);
- limiter / noise_gate NaN (B08);
- the euclidean / burst NaN raise (B11).

## Remaining concerns
- The §5.4 sum/mean list rests on a probe with mono companion inputs. Where a module reads a CV per row only when the rows match (`filter`, `delay`, `pitch_shifter`, `resampler`, `supersaw`, `sample_hold`, `slew`, `function_generator`), the matched case was checked in code, not probed for every module. Not exercised: `sampler` CVs (need a media file; voice-aware per its file) and `scope.cv` (no output).
- §5.4 still asks a port to "define one rule". The reference now has six mismatch behaviours (larger + row 0, sum-and-share, mean-and-share, row 0 only in `wavetable_morph`, truncate in `cv_math`, fail). That is Matthew's call.
- §2.1's convolver behaviour (silent re-load attempts every block) is a reference bug a port should not copy. The chapter describes it and the module file flags it.
- `vowel.md` (≈146 lines) and `autopan.md` (≈135) are long but within the ≤ 160 target.
- Concurrency: QA-A and QA-B ran at the same time. I edited the engine chapter only with exact-match replacements after confirming it was unchanged since 04:10. A later reviewer touching §2.1, §3.4, §3.5, §5.4 or §6.1 should re-read those passages.
