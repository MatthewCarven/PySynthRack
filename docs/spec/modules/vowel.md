# `vowel` — Vowel
> Formant filter: five parallel resonances shaped like a sung A/E/I/O/U, morphable by knob or CV, with a throat-size shift.

| Property | Value |
|---|---|
| Category | Filters & EQ |
| Reference class | `Vowel` — `src/pysynthrack/modules/vowel.py` |
| Reference renderer | `_render_vowel` — `src/pysynthrack/audio/renderers/eq_filter.py` |
| Polyphony | Voice-aware on `in` (layout-deciding): each row has its own filter memory. The vowel and the shift are shared by every row (one value per block, or per sample in `"sample"` mode); a voice-buffer `vowel_cv` / `formant_cv` is **summed** over its rows (the house collapse) first |
| Channels | Mono |
| Latency | None |
| External resources | None (the formant table below is built in) |

## What it does
Gives any sound a vowel. A sung vowel is a handful of resonances (formants)
whose frequencies the mouth sets; this module applies five of them, from the
classic five-formant table for A, E, I, O, U in five voice types, to whatever
it is fed: a supersaw becomes a choir, noise a whisper, a drum loop something
that talks. `vowel` slides continuously A → E → I → O → U, `formant` changes
the throat size (child ↔ giant) without changing the vowel, and `custom` lets
you tune the five resonances by hand.

## Inputs
| Port | Kind | Meaning, range & units | When unpatched |
|---|---|---|---|
| `in` | audio | The source. | Output is silence and the filter memory is discarded (re-patching starts from rest). |
| `vowel_cv` | cv | Adds `cv_depth · cv` vowels to `vowel`; the result is clamped to 0…4. `cv_rate` `"block"`: the block mean (a non-finite mean is ignored). `"sample"`: per sample, quantised (Behaviour). | Vowel = `vowel`. |
| `formant_cv` | cv | Adds `formant_cv_depth · cv` octaves to the throat shift, block mean in both `cv_rate`s (a non-finite mean is ignored). | Shift = `formant` / 12 octaves. |

## Outputs
| Port | Kind | What it carries (range & units) |
|---|---|---|
| `out` | audio | `(1 − mix) · in + mix · wet` (exactly `wet` at `mix` 1); same layout as `in`. |

## Parameters
| Key | Type | Default | Range / options | Unit | What it does |
|---|---|---|---|---|---|
| `vowel` | float | `0.0` | 0…4 (engine clamps) | vowels | 0 = A, 1 = E, 2 = I, 3 = O, 4 = U; fractions morph between neighbours (1.5 = halfway E → I). |
| `voice` | enum | `"tenor"` | `"soprano"`, `"alto"`, `"countertenor"`, `"tenor"`, `"bass"`, `"custom"` | — | Formant table. `"custom"`: frequencies from `f1`…`f5`, bandwidths and levels from the tenor table. Any other value acts as `"tenor"`. |
| `resonance` | float | `1.0` | 0.25…4 (engine clamps) | × table Q | Multiplies every formant's Q: higher = narrower, more vowel, more ring. |
| `gain` | float | `6.0` | −12…24 (engine clamps) | dB | Makeup on the wet signal (a formant bank passes only what sits near its peaks; the wet is ~15 dB down on a saw). |
| `mix` | float | `1.0` | 0…1 (engine clamps); the UI field is unbounded | — | Dry/wet. 0 = `in` exactly: the filter does not run and its memory is discarded. |
| `cv_depth` | float | `2.0` | UI 0…4; engine clamps −10…10 | vowels per CV unit | Scales `vowel_cv`. 0 disables it. |
| `cv_rate` | enum | `"block"` | `"block"`, `"sample"` | — | How often `vowel_cv` is read (Behaviour). Any other value acts as `"block"`. |
| `formant` | float | `0.0` | −24…24 (engine clamps) | st | Throat size: up = smaller mouth (a child at +12), down = larger (a giant at −12). |
| `formant_cv_depth` | float | `1.0` | UI 0…4; engine clamps −10…10 | octaves per CV unit | Scales `formant_cv` (1 = 1 V/oct). |
| `f1` | float | `650.0` | 50…8000 (engine clamps) | Hz | `custom` voice: formant 1 frequency. Ignored by the table voices. |
| `f2` | float | `1080.0` | 50…8000 (engine clamps) | Hz | `custom`: formant 2. |
| `f3` | float | `2650.0` | 50…8000 (engine clamps) | Hz | `custom`: formant 3. |
| `f4` | float | `2900.0` | 50…8000 (engine clamps) | Hz | `custom`: formant 4. |
| `f5` | float | `3250.0` | 50…8000 (engine clamps) | Hz | `custom`: formant 5. Defaults = tenor A, so `custom` starts as the tenor's A. |

A non-numeric value in a float parameter reads as that parameter's default.

## Behaviour
- **Filter.** `wet = 10^(gain/20) · Σ_k L_k · BP_k(in)`, k = 1…5: five
  band-passes in parallel, each with 0 dB gain at its centre F_k and
  `Q_k = max(0.1, resonance · F_k / B_k)`, weighted by the linear level L_k.
- **Position.** For v in 0…4: i = min(⌊v⌋, 3), t = v − i, between table rows
  i and i+1: `F = F_i^(1−t) · F_(i+1)^t` (geometric), B linear in Hz, level
  linear in dB. Whole numbers give the table rows exactly.
- **Custom voice.** F_k = `f1`…`f5` whatever v is; B and levels are the tenor
  table's at v, so `vowel` reshapes the resonances' widths and levels instead
  of moving them. The bandwidths stay in Hz, so a formant dragged high is
  relatively narrow (`resonance` is the fix).
- **Throat shift.** `s = clamp(formant/12 + formant_cv_depth · cv, −4, +4)`
  octaves, `r = 2^s`. Every F and B is multiplied by r, so Q is kept (the same
  vowel in a different throat); a shifted F above 0.45·fs parks at 0.45·fs
  while its bandwidth keeps scaling (that formant broadens). s = 0 renders
  bit-identically to no shift. Tenor A's F1 peak measures 342 / 661 / 1338 Hz
  at −12 / 0 / +12 st.
- **`cv_rate` "block".** One vowel per block:
  `v = clamp(vowel + cv_depth · mean(vowel_cv), 0, 4)`; it steps at block
  boundaries.
- **`cv_rate` "sample".** Per sample:
  `v[n] = vowel + 0.02 · round(cv_depth · cv[n] / 0.02)` (ties to even), the
  step count limited so v stays in 0…4; a non-finite sample adds nothing.
  The response changes wherever the quantised value changes, with the filter
  memory carried across, so nothing clicks. The grid is relative to the knob:
  an idle or unpatched jack, or `cv_depth` 0, renders bit-identically to
  `"block"`.
- The filter memory is carried across blocks and response changes. It is
  discarded when `in` is unpatched, when `mix` ≤ 0, and when the row count
  changes (mono counts as one row).
- Non-finite audio is not scrubbed: one NaN/inf sample turns the output NaN
  until the memory is discarded.
- Block-size independent and bit-exact at constant settings; in `"sample"`
  mode also under a moving CV.

### Formant table
Per voice and vowel: F1…F5 frequencies (Hz), levels (dB), bandwidths (Hz).

| Voice | Vowel | Frequencies | Levels | Bandwidths |
|---|---|---|---|---|
| soprano | A | 800 1150 2900 3900 4950 | 0 −6 −32 −20 −50 | 80 90 120 130 140 |
| soprano | E | 350 2000 2800 3600 4950 | 0 −20 −15 −40 −56 | 60 100 120 150 200 |
| soprano | I | 270 2140 2950 3900 4950 | 0 −12 −26 −26 −44 | 60 90 100 120 120 |
| soprano | O | 450 800 2830 3800 4950 | 0 −11 −22 −22 −50 | 70 80 100 130 135 |
| soprano | U | 325 700 2700 3800 4950 | 0 −16 −35 −40 −60 | 50 60 170 180 200 |
| alto | A | 800 1150 2800 3500 4950 | 0 −4 −20 −36 −60 | 80 90 120 130 140 |
| alto | E | 400 1600 2700 3300 4950 | 0 −24 −30 −35 −60 | 60 80 120 150 200 |
| alto | I | 350 1700 2700 3700 4950 | 0 −20 −30 −36 −60 | 50 100 120 150 200 |
| alto | O | 450 800 2830 3500 4950 | 0 −9 −16 −28 −55 | 70 80 100 130 135 |
| alto | U | 325 700 2530 3500 4950 | 0 −12 −30 −40 −64 | 50 60 170 180 200 |
| countertenor | A | 660 1120 2750 3000 3350 | 0 −6 −23 −24 −38 | 80 90 120 130 140 |
| countertenor | E | 440 1800 2700 3000 3300 | 0 −14 −18 −20 −20 | 70 80 100 120 120 |
| countertenor | I | 270 1850 2900 3350 3590 | 0 −24 −24 −36 −36 | 40 90 100 120 120 |
| countertenor | O | 430 820 2700 3000 3300 | 0 −10 −26 −22 −34 | 40 80 100 120 120 |
| countertenor | U | 370 630 2750 3000 3400 | 0 −20 −23 −30 −34 | 40 60 100 120 120 |
| tenor | A | 650 1080 2650 2900 3250 | 0 −6 −7 −8 −22 | 80 90 120 130 140 |
| tenor | E | 400 1700 2600 3200 3580 | 0 −14 −12 −14 −20 | 70 80 100 120 120 |
| tenor | I | 290 1870 2800 3250 3540 | 0 −15 −18 −20 −30 | 40 90 100 120 120 |
| tenor | O | 400 800 2600 2800 3000 | 0 −10 −12 −12 −26 | 70 80 100 130 135 |
| tenor | U | 350 600 2700 2900 3300 | 0 −20 −17 −14 −26 | 40 60 100 120 120 |
| bass | A | 600 1040 2250 2450 2750 | 0 −7 −9 −9 −20 | 60 70 110 120 130 |
| bass | E | 400 1620 2400 2800 3100 | 0 −12 −9 −12 −18 | 40 80 100 120 120 |
| bass | I | 250 1750 2600 3050 3340 | 0 −30 −16 −22 −28 | 60 90 100 120 120 |
| bass | O | 400 750 2400 2600 2900 | 0 −11 −21 −20 −40 | 40 80 100 120 120 |
| bass | U | 350 600 2400 2675 2950 | 0 −20 −32 −28 −36 | 40 80 100 120 120 |

## Node UI
Standard controls, with labels: a slider "vowel (A E I O U)" (0…4); combos for
`voice` and "cv_rate (vowel_cv)"; drag fields "resonance (x table Q)"
(0.25…4), `gain` (−12…24 dB), `cv_depth` ("vow/unit", 0–4), "formant (giant
< 0 < child)" (−24…24 st), `formant_cv_depth` (oct/unit, 0–4) and "f1
(custom)" … "f5 (custom)" (50–8000 Hz). `mix` is a plain drag field with no
range (flagged).

## Persistence
All parameters are saved; patches from before `formant`, `cv_rate` or
`f1`…`f5` existed load with their defaults. Filter memory is runtime-only.

## Reconstruction notes
- Reference: five RBJ "constant 0 dB peak" band-pass biquads in parallel; the
  table is the five-formant table printed in the Csound manual. In
  `"sample"` mode it splits each block into runs of constant quantised vowel.
- Measured: white noise through tenor A / E / I / O / U peaks at 666 / 397 /
  285 / 378 / 361 Hz (table F1 650 / 400 / 290 / 400 / 350).
- Invariants pinned by tests: `vowel` 0.5 + depth 2 × CV 0.75 renders
  bit-identically to `vowel` 2; a CV past U holds U; `gain` 6.0206 dB doubles
  the wet; `mix` 0 returns the input buffer itself, and `mix` 0.5 is the
  blend; one voice row equals the mono render; ±12 st moves the peak an
  octave; `formant_cv` +1 at depth 1 equals `formant` +12 bit-exact; a CV of
  1e6 equals +4 octaves (ratio 16) with formants past 0.45·fs parked; a
  non-finite CV equals unpatched; a constant CV is bit-exact at blocks 64 and
  512; `"sample"` with nothing moving equals `"block"`; `custom` with the tenor
  frequencies at `vowel` 0 equals tenor; `f1`…`f5` do nothing to table voices.
