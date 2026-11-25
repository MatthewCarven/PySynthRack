# `motion_eq` — Motion EQ
> Four peaking bands like `parametric_eq`, each with CV inputs for its centre (1 V/oct), gain (dB) and Q (doublings).

| Property | Value |
|---|---|
| Category | Filters & EQ |
| Reference class | `MotionEQ` — `src/pysynthrack/modules/motion_eq.py` |
| Reference renderer | `_render_motion_eq` — `src/pysynthrack/audio/renderers/eq_filter.py` |
| Polyphony | Voice-aware on `in` (layout-deciding): each row has its own filter memory. All twelve CVs are block-rate and shared by every row; a voice-buffer CV is **summed** over its rows (the house collapse) before the block mean |
| Channels | Mono (no stereo jack, unlike `parametric_eq`) |
| Latency | None |
| External resources | None |

## What it does
The animated EQ: four bells whose centres glide, whose gains breathe and whose
widths focus under CV. Patch LFOs or envelopes into the per-band jacks and four
peaks or notches move independently round the spectrum; an envelope on a gain
jack blooms a presence peak on every note, one on a Q jack sharpens a broad
shape into a resonant sting. With nothing patched it is exactly a
`parametric_eq` with the same settings.

## Inputs
| Port | Kind | Meaning, range & units | When unpatched |
|---|---|---|---|
| `in` | audio | Signal to EQ. | Output is silence; the filter memory is kept and resumes when re-patched. |
| `band1_freq_cv` | cv | Band 1 centre = `band1_freq · 2^(cv_depth · cv)` (block mean), then the 20…0.45·fs clamp. | Centre = `band1_freq`. |
| `band2_freq_cv` | cv | As `band1_freq_cv`, for band 2. | Centre = `band2_freq`. |
| `band3_freq_cv` | cv | As `band1_freq_cv`, for band 3. | Centre = `band3_freq`. |
| `band4_freq_cv` | cv | As `band1_freq_cv`, for band 4. | Centre = `band4_freq`. |
| `band1_gain_cv` | cv | Band 1 gain = `clamp(band1_gain + gain_cv_depth · cv, −24, +24)` dB (block mean). | Gain = `band1_gain`, not clamped. |
| `band2_gain_cv` | cv | As `band1_gain_cv`, for band 2. | Gain = `band2_gain`. |
| `band3_gain_cv` | cv | As `band1_gain_cv`, for band 3. | Gain = `band3_gain`. |
| `band4_gain_cv` | cv | As `band1_gain_cv`, for band 4. | Gain = `band4_gain`. |
| `band1_q_cv` | cv | Band 1 Q = `band1_q · 2^(q_cv_depth · cv)` (block mean), then the 0.1…20 clamp. +1 at the default depth doubles the Q (narrower), −1 halves it. | Q = `band1_q`. |
| `band2_q_cv` | cv | As `band1_q_cv`, for band 2. | Q = `band2_q`. |
| `band3_q_cv` | cv | As `band1_q_cv`, for band 3. | Q = `band3_q`. |
| `band4_q_cv` | cv | As `band1_q_cv`, for band 4. | Q = `band4_q`. |

## Outputs
| Port | Kind | What it carries (range & units) |
|---|---|---|
| `out` | audio | `in` through the four bands; same layout as `in`. |

## Parameters
| Key | Type | Default | Range / options | Unit | What it does |
|---|---|---|---|---|---|
| `band1_freq` | float | `120.0` | UI 20…20000; engine clamps the effective centre (after CV) to 20…0.45·fs | Hz | Band 1 centre: the static value and the base its freq CV sweeps around. |
| `band1_gain` | float | `0.0` | UI −24…24; engine unclamped unless `band1_gain_cv` is cabled (then ±24 after CV) | dB | Band 1 boost / cut; 0 = exactly transparent. |
| `band1_q` | float | `1.0` | UI 0.1…20; engine clamps the effective Q (after CV) to 0.1…20 | Q | Band 1 width. |
| `band2_freq` | float | `500.0` | as band 1 | Hz | Band 2 centre. |
| `band2_gain` | float | `0.0` | as band 1 | dB | Band 2 boost / cut. |
| `band2_q` | float | `1.0` | as band 1 | Q | Band 2 width. |
| `band3_freq` | float | `1800.0` | as band 1 | Hz | Band 3 centre. |
| `band3_gain` | float | `0.0` | as band 1 | dB | Band 3 boost / cut. |
| `band3_q` | float | `1.0` | as band 1 | Q | Band 3 width. |
| `band4_freq` | float | `6000.0` | as band 1 | Hz | Band 4 centre. |
| `band4_gain` | float | `0.0` | as band 1 | dB | Band 4 boost / cut. |
| `band4_q` | float | `1.0` | as band 1 | Q | Band 4 width. |
| `cv_depth` | float | `1.0` | UI 0…4; engine unclamped | octaves per CV unit | Shared by all four `band{i}_freq_cv`. 0 disables them. |
| `gain_cv_depth` | float | `6.0` | UI 0…18; engine unclamped | dB per CV unit | Shared by all four `band{i}_gain_cv` (a ±1 LFO breathes ±6 dB by default). |
| `q_cv_depth` | float | `1.0` | UI 0…4; engine unclamped | Q doublings per CV unit | Shared by all four `band{i}_q_cv`. 0 disables them. |

## Behaviour
- Band shape, series order, exact 0 dB transparency and boost/cut symmetry
  are `parametric_eq`'s (RBJ peaking bells).
- Every CV is read once per block as its block mean (engine §3.5: a
  non-finite mean is "no modulation"; the octave and doubling exponents are
  clipped to ±64), so the bands step at block boundaries. A CV alternating
  +1/−1 sample by sample has a zero mean and does nothing.
- The depths are shared; per-band sensitivity needs a `cv_scale` in front of
  the individual jack.
- With every CV unpatched or zero, the render is bit-identical to a
  `parametric_eq` with the same twelve parameters. With every band at 0 dB
  the freq and Q CVs cannot colour the sound (the output is the input).
- **Gain-clamp quirk:** cabling a band's gain CV applies the ±24 dB clamp to
  that band even at `gain_cv_depth` 0. This only shows for a static gain set
  beyond ±24 (typed or in the file), where depth 0 then differs from unpatched.
- Layout changes clear the memory; non-finite audio sticks as NaN until the
  memory is cleared; block-size independent to rounding (all as
  `parametric_eq`).

## Node UI
Standard controls only, as `parametric_eq` per band (drag `band{i}_freq`,
sliders `band{i}_gain` and `band{i}_q`), plus drag fields for `cv_depth`
(oct/unit, 0–4), `gain_cv_depth` (dB/unit, 0–18) and `q_cv_depth` (labelled
"dbl/unit", 0–4).

## Persistence
All fifteen parameters are saved; older patches without `gain_cv_depth` or
`q_cv_depth` load with the defaults. Filter memory is runtime-only.

## Reconstruction notes
- Reference: `parametric_eq`'s peaking cascade with per-block coefficients.
- Invariants pinned by tests: unpatched ≡ `parametric_eq` bit-exact; a band
  CV equals the corresponding static shift and leaves the other bands alone;
  freq/gain/Q CVs at depth 0 equal unpatched; gain CV past ±24 dB equals a
  static ±24; Q CV past the rails equals a static Q of 20 or 0.1; one active
  row of a voice buffer equals the mono render; two blocks equal one double
  block.
