# `flanger` — Flanger
> Swept resonant comb (short LFO-swept delay with bipolar feedback), stereo, with through-zero mode, clock sync and a manual jack.

| Property | Value |
|---|---|
| Category | Effects |
| Reference class | `Flanger` — `src/pysynthrack/modules/flanger.py` |
| Reference renderer | `_render_flanger` — `src/pysynthrack/audio/renderers/modfx.py` |
| Polyphony | Mono: a voice buffer on any input is summed to one signal first (the house collapse; a clock reads high while any row is high); inputs collapse independently |
| Channels | Mono in → stereo out: two independent combs fed the same input, their LFOs `spread` apart |
| Latency | None on the dry path. In through-zero mode the whole wet sits `manual` ms late (its reference tap); the dry is not compensated |
| External resources | None |

## What it does
Mixes the input with a very short delayed copy of itself whose delay an
internal sine LFO sweeps: a comb of evenly spaced notches slides up and down
the spectrum — the jet whoosh. Feedback recirculates the delayed signal and
sharpens the comb into ringing peaks (positive = bright, negative = hollow,
odd-harmonic). With `through_zero` on it becomes a tape-style flanger whose
relative delay passes through zero. A `clock` locks the sweep to a tempo.

## Inputs
| Port | Kind | Meaning, range & units | When unpatched |
|---|---|---|---|
| `in` | audio | Signal to flange. | Both outputs are silence. |
| `rate_cv` | cv | LFO rate, read **per sample**: `rate_eff = clamp(rate · 2^(cv_depth · cv), 0.01, 20)` Hz, integrated into the phase (glides, no steps). Ignored while the clock lock holds. | The LFO runs at `rate`. |
| `manual_cv` | cv | Centre delay, read **per sample**: `manual_eff = clamp(manual · 2^(manual_depth · cv), 0.1, 10)` ms — +1 doubles the delay (the comb moves down an octave). Exponent clipped to ±64; a non-finite sample = no modulation. In through-zero mode it moves the reference tap too, so the crossing travels. | The centre is `manual`. |
| `clock` | gate | Tempo sync: one full sweep every `division` ticks (see Behaviour). | Free-running at `rate`. |

## Outputs
| Port | Kind | What it carries (range & units) |
|---|---|---|
| `out_l` | audio | `(1 − mix) · in + mix · wet_L`. |
| `out_r` | audio | `(1 − mix) · in + mix · wet_R`; identical to `out_l` when `spread` = 0 or `depth` = 0. |

## Parameters
| Key | Type | Default | Range / options | Unit | What it does |
|---|---|---|---|---|---|
| `rate` | float | `0.3` | UI 0.05…10; engine clamps 0.01…20 | Hz | Free-running LFO speed (also the fallback whenever no clock lock holds). |
| `division` | float | `4.0` | 0.25…64 | clock ticks per sweep | Sweep length while the clock lock holds (4 = one sweep per bar of four quarter ticks). Inert otherwise. |
| `depth` | float | `0.7` | 0…1 | — | Sweep size (standard: ±4·`depth` ms around the centre; through-zero: see Behaviour). 0 stops the sweep. |
| `manual` | float | `1.5` | 0.1…10 | ms | Centre delay. Short = high, tight comb; long = low, hollow. |
| `feedback` | float | `0.5` | −0.95…0.95 | — | Regeneration, bipolar. 0 = plain comb. |
| `mix` | float | `0.5` | 0…1 | — | Dry/wet; the comb is deepest near 0.5. 0 = the dry input, sample for sample. |
| `spread` | float | `0.5` | 0…1 | × 180° | R's LFO phase offset from L: 0 = in step (mono), 0.5 = a quarter cycle, 1 = a half cycle (counter-sweeping). L never changes. |
| `cv_depth` | float | `1.0` | UI 0…4; engine unclamped | octaves per CV unit | Scales `rate_cv`. 0 disables it. |
| `manual_depth` | float | `1.0` | UI 0…4; engine unclamped | octaves per CV unit | Scales `manual_cv`. 0 disables it. |
| `through_zero` | bool | `false` | `false`, `true` | — | Off: standard positive-delay flanger. On: through-zero (tape) mode. |
| `polarity` | float | `1.0` | −1…1 | — | Through-zero only: +1 additive bloom at the crossing, −1 subtractive null, blended between. |

Ranges without "UI/engine" are both the UI range and the engine clamp.

## Behaviour
- **Standard mode.** Per channel c: `d_c = manual_eff + 4·depth·sin(2π φ_c)`
  ms, floored at 2 samples (≈ 0.045 ms) — a sweep that would go lower sits
  on the floor (at the defaults, about a third of every cycle). The line is
  written with `in + feedback · tap_c`, and `wet_c = tap_c`, the fractional
  read at `d_c`.
- **Through-zero mode.** A reference tap at `D0 = manual_eff` and a moving
  tap at `D0 + depth · max(D0 − 4 samples, 0) · sin(2π φ_c)`, floored at
  4 samples, so the relative delay crosses zero twice per cycle (the notches
  race to infinity and the comb flips there). `wet_c = 0.5 · (ref +
  polarity · moving)`; the line is written with `in + feedback · moving`.
  At `depth` 0 the taps coincide: `wet = ref · (1 + polarity)/2`.
- **LFO.** One sine: L at phase φ, R at φ + `spread`/2 cycle. Block-rate
  parameters (all except the two CVs) are read once per block; a `rate`
  change keeps the phase continuous.
- **Clock sync.** Rising edges are timed on an absolute sample count. The
  lock engages at the second edge; until then (and with `clock` unpatched)
  the sweep free-runs. Locked: period = (samples between the last two edges)
  × `division`, phase = (n − anchor)/period mod 1, and `rate`/`rate_cv` are
  ignored. Engaging and every later period change keep the current phase
  (no jump). A stopped clock keeps its last period; the first edge after a
  pause measures the pause as one long period. Unpatching resumes
  free-running from the locked phase.
- Toggling `through_zero` clears both delay lines and restarts the LFO at
  phase 0 (a brief gap in the wet); a measured clock period survives it.
- Exactly block-size independent — free-running, locked, with both CVs
  moving and in through-zero mode — including block-size changes.

## Node UI
Standard controls: drag fields for `rate` (Hz), `division` (ticks), `manual`
(ms), `cv_depth` and `manual_depth` (oct/unit); sliders for `depth`,
`feedback` (±0.95), `mix`, `spread` and `polarity` (±1); a checkbox for
`through_zero`.

## Persistence
All parameters above are saved in the patch. Delay lines, LFO phase and the
clock measurement are runtime-only.

## Reconstruction notes
- Reference: per-channel linearly interpolated fractional delay with
  feedback, run per sample (a read can depend on the sample just written).
- Invariants pinned by tests: `mix` 0 bit-exact dry in both modes; `spread`
  0 → L = R bit-exact, and L is identical at every `spread`; `division` and
  `manual_depth` inert with their jacks unpatched; one clock edge is not a
  period (render = unpatched); a zero or non-finite CV = unpatched; through-
  zero identity render(+1) + render(−1) = 2·render(0) at feedback 0; a
  1-row voice buffer = mono; bit-identical at 64 / 128 / 512 / 1000 with
  every feature live.
- Measured L/R correlation on noise at `depth` 1: 1.000 / 0.579 / 0.497 at
  `spread` 0 / 0.5 / 1.
