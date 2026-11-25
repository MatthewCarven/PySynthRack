# `phaser` — Phaser
> Swept allpass-notch phaser (4/6/8 stages, bipolar feedback), stereo, with clock sync and a manual jack.

| Property | Value |
|---|---|
| Category | Effects |
| Reference class | `Phaser` — `src/pysynthrack/modules/phaser.py` |
| Reference renderer | `_render_phaser` — `src/pysynthrack/audio/renderers/modfx.py` |
| Polyphony | Mono: a voice buffer on any input is summed to one signal first (the house collapse; a clock reads high while any row is high); inputs collapse independently |
| Channels | Mono in → stereo out: two independent allpass chains fed the same input, their LFOs `spread` apart |
| Latency | None |
| External resources | None |

## What it does
Runs the input through a chain of allpass stages (flat level, rotating
phase) and sums the result with the dry signal: wherever the chain has
turned a frequency half a cycle, the two cancel and a notch appears — one
notch per pair of stages, spread unevenly (softer than the `flanger`'s
harmonic comb). An internal sine LFO sweeps the stages' break frequency so
the notches glide; feedback sharpens them into vocal peaks. A `clock` locks
the sweep to a tempo; `manual_cv` moves the notches from an envelope.

## Inputs
| Port | Kind | Meaning, range & units | When unpatched |
|---|---|---|---|
| `in` | audio | Signal to phase. | Both outputs are silence. |
| `rate_cv` | cv | LFO rate, read **per sample**: `rate_eff = clamp(rate · 2^(cv_depth · cv), 0.01, 20)` Hz, integrated into the phase (glides, no steps). Ignored while the clock lock holds. | The LFO runs at `rate`. |
| `manual_cv` | cv | Sweep centre, read **per sample**: `center_eff = clamp(center · 2^(manual_depth · cv), 100, 6000)` Hz — +1 moves the notches up an octave. Exponent clipped to ±64; a non-finite sample = no modulation. Stacks with the LFO. | The centre is `center`. |
| `clock` | gate | Tempo sync: one full sweep every `division` ticks (see Behaviour). | Free-running at `rate`. |

## Outputs
| Port | Kind | What it carries (range & units) |
|---|---|---|
| `out_l` | audio | `(1 − mix) · in + mix · wet_L`. |
| `out_r` | audio | `(1 − mix) · in + mix · wet_R`; identical to `out_l` when `spread` = 0 or `depth` = 0. |

## Parameters
| Key | Type | Default | Range / options | Unit | What it does |
|---|---|---|---|---|---|
| `rate` | float | `0.5` | UI 0.05…10; engine clamps 0.01…20 | Hz | Free-running LFO speed (also the fallback whenever no clock lock holds). |
| `division` | float | `4.0` | 0.25…64 | clock ticks per sweep | Sweep length while the clock lock holds. Inert otherwise. |
| `depth` | float | `0.6` | 0…1 | fraction of ±2 octaves | Sweep width: the break frequency swings ±2·`depth` octaves around the centre. 0 = static notches. |
| `center` | float | `800.0` | 100…6000 | Hz | Sweep centre ("manual"). Low = throaty, high = airy. |
| `feedback` | float | `0.4` | −0.95…0.95 | — | Resonance, bipolar. 0 = plain notches; + = ringing/vocal; − = hollow. |
| `stages` | int | `6` | `4`, `6`, `8`; other values snap to the nearest (ties to the smaller) | stages | Allpass count = 2 / 3 / 4 notches. Changing it clears the chains and restarts the LFO. |
| `mix` | float | `0.5` | 0…1 | — | Dry/wet; notches deepest at 0.5. 0 = the dry input, sample for sample. |
| `spread` | float | `0.5` | 0…1 | × 180° | R's LFO phase offset from L: 0 = in step (mono), 0.5 = a quarter cycle, 1 = a half cycle. L never changes. |
| `cv_depth` | float | `1.0` | UI 0…4; engine unclamped | octaves per CV unit | Scales `rate_cv`. 0 disables it. |
| `manual_depth` | float | `1.0` | UI 0…4; engine unclamped | octaves per CV unit | Scales `manual_cv`. 0 disables it. |

Ranges without "UI/engine" are both the UI range and the engine clamp.

## Behaviour
- Per channel c and per sample: break frequency `fc = center_eff ·
  2^(2·depth·sin(2π φ_c))`, clamped 20 Hz…0.45·fs. Every stage is a
  first-order allpass at `fc` (unity gain; phase 0° at DC, −90° at `fc`,
  −180° at Nyquist). The chain input is `in + feedback · (chain output one
  sample earlier)`; `wet_c` = the chain output.
- Notch positions (`mix` 0.5, `feedback` 0, N stages): k = 1…N/2 notches at
  `tan(π f_k/fs) = tan(π fc/fs) · tan((2k − 1)π/(2N))` — for N = 4 about
  0.41·fc and 2.41·fc. Feedback moves and sharpens them.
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
- A `stages` change clears both chains and the feedback memory and restarts
  the LFO at phase 0; a measured clock period survives it.
- Exactly block-size independent (free-running, locked, both CVs moving),
  including block-size changes.

## Node UI
Standard controls: drag fields for `rate` (Hz), `division` (ticks), `center`
(Hz), `cv_depth` and `manual_depth` (oct/unit); sliders for `depth`,
`feedback` (±0.95), `mix` and `spread`; a dropdown for `stages` (4 / 6 / 8).

## Persistence
All parameters above are saved in the patch. After a dropdown edit `stages`
is saved as a string (`"4"`, `"6"`, `"8"`); a reader must accept a number or
a numeric string. Allpass memory, LFO phase and the clock measurement are
runtime-only.

## Reconstruction notes
- Reference: bilinear first-order allpass stages (coefficient
  `(t − 1)/(t + 1)`, `t = tan(π fc/fs)`) updated per sample, run per sample
  because of the one-sample feedback.
- Invariants pinned by tests: `mix` 0 bit-exact dry; `spread` 0 → L = R
  bit-exact; L identical at every `spread`; `depth` 0 gives L = R whatever
  `spread`; more stages → more notches; `"8"` renders as 8; one clock edge
  is not a period; a zero or non-finite CV = unpatched; a 1-row voice buffer
  = mono; bit-identical at 64 / 128 / 512 / 1000 with every feature live.
- Measured L/R correlation on noise at `depth` 1: 1.000 / 0.698 / 0.675 at
  `spread` 0 / 0.5 / 1.
