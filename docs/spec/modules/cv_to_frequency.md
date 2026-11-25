# `cv_to_frequency` — CV To Frequency
> CV-controlled oscillator whose pitch follows its own three-point CV→Hz curve, log or linear, with an optional separate curve for negative CV.

| Property | Value |
|---|---|
| Category | Sources |
| Reference class | `CVToFrequency` — `src/pysynthrack/modules/cvtofrequency.py` |
| Reference renderer | `_render_cv_to_frequency` — `src/pysynthrack/audio/renderers/cv_routing.py` |
| Polyphony | Voice-aware via `cv`: a voice buffer gives the same rows out, each row with its own phase. Mono or unpatched `cv` gives one mono phase. A change of row count, or between mono and voice, restarts every phase at 0 |
| Channels | Mono |
| Latency | None |
| External resources | None |

## What it does
An oscillator and a CV→pitch map in one node. You choose the frequency at
CV 0, 0.5 and 1; the module interpolates between them, in equal octaves
(`log`) or equal Hz (`linear`, deliberately bent). Feed it an LFO, an
envelope or a `constant` for sweeps, blips and drones. Unlike `oscillator`,
it does not follow the 1 V/oct pitch bus.

## Inputs
| Port | Kind | Meaning, range & units | When unpatched |
|---|---|---|---|
| `cv` | cv | Pitch control, per sample, through the curve below: 0 → `f0`, 0.5 → `fm`, 1 → `f1`. Values outside 0…1 clamp to the end anchors (negative values use the negative curve when it is enabled). | The module plays at the fixed `freq` (it is a sound source, not a passthrough). |

## Outputs
| Port | Kind | What it carries (range & units) |
|---|---|---|
| `out` | audio | The waveform at unit amplitude (±1), mono or one row per `cv` row. |

## Parameters
| Key | Type | Default | Range / options | Unit | What it does |
|---|---|---|---|---|---|
| `waveform` | enum | `"sine"` | `"sine"`, `"saw"`, `"square"`, `"triangle"`, `"saw_blep"`, `"square_blep"`, `"triangle_blep"`, `"saw_wt"`, `"square_wt"`, `"triangle_wt"` | — | The `oscillator`'s ten shapes, defined in its waveform table, with the square fixed at 50 %. Other values follow the `oscillator`'s rule: a known shape with an unknown suffix plays the naive shape (`sine_blep` plays the plain sine); any other shape name outputs silence. |
| `f0` | float | `110.0` | UI 20…20000; engine unclamped | Hz | Frequency at CV 0. |
| `fm` | float | `440.0` | UI 20…20000; engine unclamped | Hz | Frequency at CV 0.5. |
| `f1` | float | `1760.0` | UI 20…20000; engine unclamped | Hz | Frequency at CV 1. |
| `freq` | float | `440.0` | UI 20…20000; engine unclamped | Hz | Fixed frequency while `cv` is unpatched. |
| `mode` | enum | `"log"` | `"log"`, `"linear"` | — | Interpolation on the positive curve. Any value other than `"log"` is linear. |
| `negative_enabled` | bool | `false` | `true` / `false` | — | Off: CV is clamped to 0…1. On: CV < 0 uses the negative curve. |
| `f0_neg` | float | `110.0` | UI 20…20000; engine unclamped | Hz | Frequency just below CV 0. Set it equal to `f0` for a smooth zero crossing, or different for a deliberate step. |
| `fm_neg` | float | `440.0` | UI 20…20000; engine unclamped | Hz | Frequency at CV −0.5. |
| `f1_neg` | float | `1760.0` | UI 20…20000; engine unclamped | Hz | Frequency at CV −1 and below. |
| `mode_neg` | enum | `"log"` | `"log"`, `"linear"` | — | Interpolation on the negative curve, independent of `mode`. |

## Behaviour
- **Curve** `M(c; A, B, C, m)` for c in 0…1. For c < 0.5, t = 2c and the
  frequency moves from A to B; for c ≥ 0.5, t = 2c − 1 and it moves from B
  to C. In `log` mode, `f = 2^(log₂A′ + t · (log₂B′ − log₂A′))`, where each
  anchor is first floored at 10⁻⁶ Hz. In linear mode, `f = A + t · (B − A)`
  with the anchors as given (0 or negative values allowed: a negative
  frequency runs the phase backwards).
- **Per sample**, with negative off: `f[n] = M(clamp(cv[n], 0, 1); f0, fm, f1, mode)`.
  With negative on, CV ≥ 0 maps the same way, and CV < 0 gives
  `M(min(−cv, 1); f0_neg, fm_neg, f1_neg, mode_neg)`. CV exactly 0 belongs
  to the positive curve.
- **Phase:** free-running and never reset by the signal. A fresh mono module
  with `cv` unpatched starts at phase 0; with `cv` patched, the first sample
  is already one increment in. Patching or unpatching `cv` continues the
  phase seamlessly, and a `freq` edit continues from the current phase.
  Idle voice rows (CV 0) keep running at `f0`.
- The phase follows the instantaneous frequency sample by sample (audio-rate
  CV gives true FM), with no slew. Every waveform renders identically at any
  block size, mono and per row. A one-row voice buffer renders exactly as
  mono.
- The anti-aliased shapes behave as in `oscillator` (PolyBLEP corrections;
  wavetable band chosen per sample and per row).
- **Non-finite `cv`:** one NaN sample poisons that row's phase for good, as
  in the oscillator family (flagged); the output bus scrubs it to silence.

## Node UI
`waveform`, `mode` and `mode_neg` dropdowns; drags for the six anchors
(20…20000, `%.0f Hz`) and for `freq` (20…20000, no unit label); a
`negative_enabled` checkbox.

## Persistence
All parameters are saved. Phases are runtime-only.

## Reconstruction notes
- Reference: the oscillator's own phase engines and waveshapers, driven by
  this curve instead of base · 2^cv.
- Pinned by tests: CV 0, 0.5 and 1 give `f0`, `fm` and `f1`; out-of-range CV
  clamps to the ends; unpatched plays `freq`. At CV 0.25, log gives
  √(f0 · fm) and linear gives (f0 + fm) / 2. The phase is continuous across
  blocks and the output finite. Voice layouts are preserved and per-row
  phases are independent.
- Pinned, negative side: when disabled it is ignored; −1 gives `f1_neg`,
  −0.5 gives `fm_neg`, and 0 belongs to the positive side; the modes are
  independent and the zero-crossing step is deliberate.
- Pinned, exactness: all ten shapes are block-size exact (64/128/512/1000)
  for the knob, a sequence, vibrato and four rows; a single row equals mono;
  a bipolar render is block-size exact; patching or unpatching `cv`
  mid-stream is seamless.
