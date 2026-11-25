# `parametric_eq` — Parametric EQ
> Four peaking (bell) bands in series, each with its own centre, gain and Q; mono, or a stereo pair on one set of knobs.

| Property | Value |
|---|---|
| Category | Filters & EQ |
| Reference class | `ParametricEQ` — `src/pysynthrack/modules/parametric_eq.py` |
| Reference renderer | `_render_parametric_eq` — `src/pysynthrack/audio/renderers/eq_filter.py` |
| Polyphony | Voice-aware per side: `in` decides `out`'s layout, `in_r` decides `out_r`'s. Each row of each side has its own filter memory; one set of band settings applies to every row and both sides. The sides may differ in layout (e.g. a voice-buffer left with a mono right) |
| Channels | Mono (`in` → `out`); stereo while a cable is drawn into `in_r` (`in_r` → `out_r` is the right side: same bands, own memory) |
| Latency | None |
| External resources | None |

## What it does
A four-band parametric equaliser. Each band is a bell that boosts or cuts
around its centre frequency, with Q setting its width. The defaults sit at
25 / 50 / 100 / 250 Hz for bass shaping, but every centre sweeps the whole
spectrum; a band left at 0 dB is exactly transparent. With `in_r` cabled the
same four bands also EQ the right side of a stereo signal: one node and one
set of knobs per stereo source, so the sides cannot drift apart.

## Inputs
| Port | Kind | Meaning, range & units | When unpatched |
|---|---|---|---|
| `in` | audio | Signal to equalise (the left side in stereo). | `out` is silence; that side's memory is kept and resumes when re-patched. |
| `in_r` | audio | Optional right side of a stereo signal. Drawing any cable into it switches the module to stereo. | Mono module: `out_r` carries nothing (downstream sees it as unpatched) and no right-side memory exists. |

## Outputs
| Port | Kind | What it carries (range & units) |
|---|---|---|
| `out` | audio | `in` through the four bands; same layout as `in`. |
| `out_r` | audio | `in_r` through the same four bands; same layout as `in_r`. Exists only while a cable is drawn into `in_r` (silence if that cable's source produced nothing). |

## Parameters
| Key | Type | Default | Range / options | Unit | What it does |
|---|---|---|---|---|---|
| `band1_freq` | float | `25.0` | UI 20…20000; engine clamps 20…0.45·fs | Hz | Band 1 centre. |
| `band1_gain` | float | `0.0` | UI −24…24; engine unclamped | dB | Band 1 boost (+) or cut (−) at the centre; 0 = exactly transparent. |
| `band1_q` | float | `1.0` | UI 0.1…20; engine clamps 0.1…20 | Q | Band 1 width: low = broad, high = narrow. |
| `band2_freq` | float | `50.0` | as band 1 | Hz | Band 2 centre. |
| `band2_gain` | float | `0.0` | as band 1 | dB | Band 2 boost / cut. |
| `band2_q` | float | `1.0` | as band 1 | Q | Band 2 width. |
| `band3_freq` | float | `100.0` | as band 1 | Hz | Band 3 centre. |
| `band3_gain` | float | `0.0` | as band 1 | dB | Band 3 boost / cut. |
| `band3_q` | float | `1.0` | as band 1 | Q | Band 3 width. |
| `band4_freq` | float | `250.0` | as band 1 | Hz | Band 4 centre. |
| `band4_gain` | float | `0.0` | as band 1 | dB | Band 4 boost / cut. |
| `band4_q` | float | `1.0` | as band 1 | Q | Band 4 width. |

## Behaviour
- **Band response.** The RBJ cookbook peaking EQ: exactly `gain` dB at the
  centre, unity far from it, Q setting the width. A cut is the exact inverse
  of the equal boost at the same Q. Bands run in series (1 → 4), so where
  they overlap their dB add.
- **Exact neutral.** A band at 0 dB passes the signal bit for bit, so with
  every band at 0 dB the output equals the input exactly (mono and voice
  buffers alike).
- Parameters are read once per block. Edits take effect at the next block and
  keep the filter memory (no reset, no click from re-initialisation).
- **Stereo.** Each side renders exactly as a lone EQ with these settings
  would: the same signal on both sides gives identical outputs, and a knob
  turned mid-stream moves both sides at the same block. Removing the `in_r`
  cable discards the right-side memory, so re-cabling starts it from rest.
- A layout change on a side (mono ↔ voice buffer, or a different row count)
  clears that side's memory; a layout change on `in` clears the right side's
  memory too.
- Non-finite input is not scrubbed: one NaN/inf sample turns that side's
  output NaN from then on, even with every band at 0 dB, until its memory is
  cleared.
- Block-size independent to rounding: renders at different block sizes
  agree to within one single-precision step (mostly bit-exact).

## Node UI
Standard controls only. Per band: a drag field for `band{i}_freq` (Hz,
20–20000) and sliders for `band{i}_gain` (−24…24 dB) and `band{i}_q`
(0.1…20).

## Persistence
All twelve parameters are saved. Filter memories are runtime-only.

## Reconstruction notes
- Reference: four RBJ cookbook peaking biquads in series (direct form I),
  shared with `motion_eq` and with `sweep_eq`'s `peak` mode.
- Invariants pinned by tests: ±12 dB at the centre (within 0.5 dB); a +12 dB,
  Q 2 band at 1 kHz moves 60 Hz by under 1 dB; a Q 0.5 bell leaks more than
  3 dB more boost an octave away than a Q 5 bell; one active row equals the
  mono render; two blocks equal one double block; stereo sides each equal a
  lone EQ bit for bit, with crossed voice rows staying apart.
