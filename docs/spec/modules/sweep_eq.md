# `sweep_eq` — Sweep EQ
> One resonant CV-swept band (band-pass wah, resonant low-pass, or a peaking bell) with dry/wet mix.

| Property | Value |
|---|---|
| Category | Filters & EQ |
| Reference class | `SweepEQ` — `src/pysynthrack/modules/sweep_eq.py` |
| Reference renderer | `_render_sweep_eq` — `src/pysynthrack/audio/renderers/eq_filter.py` |
| Polyphony | Voice-aware on `in` (layout-deciding): each row has its own filter memory; one centre per block for every row. A voice-buffer `freq_cv` is **summed** over its rows (the house collapse) before the block mean |
| Channels | Mono |
| Latency | None |
| External resources | None |

## What it does
The auto-wah / envelope-filter node: a single resonant band whose centre you
sweep with an LFO, an envelope follower, a sequencer or a keyboard. `bandpass`
is the classic wah, `lowpass` a resonant corner sweep (the acid "yoy"), and
`peak` a moving EQ bump that lifts (or cuts) the band while passing the rest
of the signal, which the plain `filter` cannot do. `mix` blends the dry
signal back in.

## Inputs
| Port | Kind | Meaning, range & units | When unpatched |
|---|---|---|---|
| `in` | audio | Signal to process. | Output is silence; the filter memory is kept and resumes when re-patched. |
| `freq_cv` | cv | Moves the centre exponentially, read as the block mean: `centre = freq · 2^(cv_depth · cv)` (1 V/oct at the default depth). A voice buffer is summed over its rows first. | Centre is exactly `freq`. |

## Outputs
| Port | Kind | What it carries (range & units) |
|---|---|---|
| `out` | audio | `mix · wet + (1 − mix) · in`; same layout as `in`. |

## Parameters
| Key | Type | Default | Range / options | Unit | What it does |
|---|---|---|---|---|---|
| `mode` | enum | `"bandpass"` | `"bandpass"`, `"lowpass"`, `"peak"` | — | Voicing (Behaviour). Any other value outputs `in` exactly and leaves the filter memory untouched. |
| `freq` | float | `800.0` | UI 20…20000; engine clamps the effective centre (after CV) to 20…0.45·fs | Hz | Centre (`bandpass`, `peak`) or corner (`lowpass`). |
| `gain` | float | `12.0` | UI −24…24; engine unclamped | dB | Bell gain at the centre, `peak` only; ignored by the other modes. 0 dB makes the band transparent. |
| `q` | float | `4.0` | UI 0.1…20; engine clamps 0.1…20 | Q | Resonance / width. In `bandpass` and `lowpass` the gain at the centre equals Q (×4 = +12 dB at the default), so back off the source level. |
| `cv_depth` | float | `1.0` | UI 0…4; engine unclamped | octaves per CV unit | Scales `freq_cv`. 0 disables the input. |
| `mix` | float | `1.0` | 0…1 (engine clamps) | — | Dry/wet: 1 = effect only, 0 = `in` sample for sample. |

## Behaviour
- **Voicings** (RBJ cookbook shapes):
  - `bandpass`: constant-skirt band-pass; gain exactly Q at the centre (−3 dB
    at Q 0.707, +12 dB at Q 4), falling 6 dB/oct each side to zero at DC.
  - `lowpass`: resonant 2-pole low-pass; unity passband, gain Q at the
    corner, −12 dB/oct above (the same response as `filter`'s lowpass).
  - `peak`: peaking bell; `gain` dB at the centre, unity far from it (the same
    response as one `parametric_eq` band).
- `freq_cv` is read once per block (block mean, engine §3.5; exponent clipped
  to ±64, a non-finite mean is "no modulation"). `mode`, `freq`, `gain`, `q`
  and `mix` are read once per block. Changes keep the filter memory.
- The clamps apply after modulation: a runaway CV pins the centre at a rail
  and the filter stays stable.
- **Exact neutrals:** `mix` 0 gives `in` bit-exact in every mode (the filter
  keeps running, so its memory stays current); `peak` with `gain` 0 at `mix` 1
  gives `in` bit-exact; an unknown `mode` gives `in` bit-exact.
- A change of `in` layout (mono ↔ voice buffer, or a different row count)
  clears the memory.
- Non-finite input is not scrubbed: one NaN/inf sample turns the output NaN
  from then on, even at `mix` 0 (0 × NaN is NaN), until the memory is cleared.
- Block-size independent (bit-exact in practice) at constant settings.

## Node UI
Standard controls only: a combo for `mode`; drag fields for `freq` (Hz,
20–20000) and `cv_depth` (oct/unit, 0–4); sliders for `gain` (−24…24 dB),
`q` (0.1…20) and `mix` (0…1).

## Persistence
All parameters are saved. Filter memory is runtime-only.

## Reconstruction notes
- Reference: one RBJ biquad in direct form I (the bandpass/lowpass
  coefficients are `filter`'s, the peak coefficients `parametric_eq`'s).
- Invariants pinned by tests: `mix` 0 bit-exact dry in every mode; `peak` at
  0 dB equals the input; `mix` 0.5 equals the average of the `mix` 1 and
  `mix` 0 renders; an unknown mode is bit-exact dry; CV +1 at depth 1 equals
  a static 2·`freq`, +0.5 at depth 2 likewise, depth 0 equals unpatched; one
  active row of a voice buffer equals the mono render in every mode; two
  blocks equal one double block.
