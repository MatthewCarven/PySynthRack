# `chorus` — Chorus
> Detuned stereo chorus: 1–6 copies on LFO-swept short delays, panned across L/R; mono in, no feedback.

| Property | Value |
|---|---|
| Category | Effects |
| Reference class | `Chorus` — `src/pysynthrack/modules/chorus.py` |
| Reference renderer | `_render_chorus` — `src/pysynthrack/audio/renderers/modfx.py` |
| Polyphony | Mono: a voice buffer on `in` or `rate_cv` is summed to one signal first (the house collapse); the two inputs collapse independently |
| Channels | Mono in → stereo out (`out_l`, `out_r`) |
| Latency | None on the dry path; the wet copies sit 4…32 ms behind it by design |
| External resources | None |

## What it does
Thickens one sound into an ensemble. The input feeds a small bank of short
delay lines, each swept by its own slice of one sine LFO; a moving delay is a
moving pitch, so every copy drifts a few cents around the original, and the
copies are panned across the stereo pair so the two channels decorrelate.
There is deliberately no feedback (a fed-back chorus is the `flanger`).

## Inputs
| Port | Kind | Meaning, range & units | When unpatched |
|---|---|---|---|
| `in` | audio | Signal to thicken. | Both outputs are silence. |
| `rate_cv` | cv | Moves the LFO rate exponentially, read **per sample**: `rate_eff = clamp(rate · 2^(cv_depth · cv), 0.01, 20)` Hz. The rate is integrated into the LFO phase, so it glides rather than stepping. | The LFO runs at `rate`. |

## Outputs
| Port | Kind | What it carries (range & units) |
|---|---|---|
| `out_l` | audio | `(1 − mix) · in + mix · wet_L`. |
| `out_r` | audio | `(1 − mix) · in + mix · wet_R`; identical to `out_l` when `voices` = 1. |

## Parameters
| Key | Type | Default | Range / options | Unit | What it does |
|---|---|---|---|---|---|
| `rate` | float | `0.6` | UI 0.05…10; engine clamps 0.01…20 | Hz | LFO speed. ~0.3 Hz is a slow drift; 3–6 Hz shades toward vibrato. |
| `depth` | float | `0.5` | 0…1 (engine clamps) | — | Sweep size: each delay swings ±8·`depth` ms around its base. 0 = static delays (a fixed comb, not the dry signal). |
| `voices` | int | `3` | 1…6 (engine rounds and clamps) | copies | Number of delayed copies. More = denser and wider. |
| `mix` | float | `0.5` | 0…1 (engine clamps) | — | Dry/wet. 0 = the dry input, sample for sample, on both outputs. |
| `cv_depth` | float | `1.0` | UI 0…4; engine unclamped | octaves per CV unit | Scales `rate_cv`. 0 disables the input. |

## Behaviour
- Copy k (k = 0…V−1, V = `voices`) has base delay `12 + 12·k/(V−1)` ms
  (V = 1: one copy at 18 ms) and LFO phase offset `k/V` cycle. Its delay is
  `base_k + 8·depth·sin(2π(φ + k/V))` ms, φ = the shared LFO phase; the read
  is fractional, so sweeps are smooth and click-free.
- Panning: copy k sits at `θ_k = (k + 0.5)/V · 90°`.
  `wet_L = Σ cos θ_k · copy_k / √(Σ cos² θ_k)`,
  `wet_R = Σ sin θ_k · copy_k / √(Σ sin² θ_k)` — an equal-power spread,
  normalised so the wet level stays near the dry level for any V. A single
  copy sits dead centre (`wet_L = wet_R` = the copy).
- `rate`, `depth`, `voices` and `mix` are read once per block (a `depth` or
  `mix` move steps at the block boundary). A `rate` change keeps the LFO
  phase continuous — the sweep never jumps.
- `rate_cv` is read per sample; a zero CV adds exactly nothing, and a
  non-finite sample is "no modulation" for that sample (exponent clipped to
  ±64 before the power).
- Exactly block-size independent, including a block size that changes
  mid-stream: the delay history and LFO phase are kept across it.

## Node UI
Standard parameter controls only: drag fields for `rate` (Hz) and `cv_depth`
(oct/unit), sliders for `depth`, `voices` (integer) and `mix`.

## Persistence
All parameters above are saved in the patch. Delay history and LFO phase are
runtime-only.

## Reconstruction notes
- Reference uses linearly interpolated modulated delay lines and a sine LFO.
- Invariants pinned by tests: `mix` 0 is bit-exact dry on both channels;
  `voices` 1 gives L = R; a zero `rate_cv` equals unpatched bit-for-bit, and
  a NaN/inf CV sample equals a zero one; output bit-identical at block sizes
  64 / 128 / 333 / 512 / 1000 / 4096 over 4–6 s with and without a moving
  `rate_cv`; a mid-run `rate` change does not jump the sweep.
