# `distortion` — Distortion
> Oversampled drive stage — soft (tanh), hard (clip) or tube (asymmetric tanh) — with post tone low-pass, level and dry/wet mix.

| Property | Value |
|---|---|
| Category | Effects |
| Reference class | `Distortion` — `src/pysynthrack/modules/distortion.py` |
| Reference renderer | `_render_distortion` — `src/pysynthrack/audio/renderers/colour.py` |
| Polyphony | Voice-aware on `in`: each row is processed independently (own filter memories); output takes `in`'s layout. `drive_cv`: mono or a 1-row voice buffer is shared; any other voice buffer must match `in`'s row count — otherwise (e.g. a 4-row CV into a mono `in`) the render fails (engine-wide silence, §6.8) |
| Channels | Mono |
| Latency | 16 samples whenever `mix` > 0 (wet and the compensated dry alike); 0 at `mix` ≤ 0 |
| External resources | None |

## What it does
The rack's drive pedal: push the signal into a saturating curve to add
harmonics. Soft is warm overdrive, hard is buzzy fuzz, tube adds even
harmonics; `tone` tames the fizz, `level` trims the result and `mix` blends
dry back for parallel distortion. `drive_cv` makes the drive bite on an
envelope or chew with an LFO.

## Inputs
| Port | Kind | Meaning, range & units | When unpatched |
|---|---|---|---|
| `in` | audio | Signal to distort. | Output is silence (mono). |
| `drive_cv` | cv | Per sample: `drive_eff[n] = clamp(drive + cv_depth · cv[n], 0.01, 60)`. | `drive_eff = clamp(drive, 0.01, 60)`. |

## Outputs
| Port | Kind | What it carries (range & units) |
|---|---|---|
| `out` | audio | `(1 − mix) · dry(n − 16) + mix · wet`; the curves keep a full-scale input within about ±1 before `level`. |

## Parameters
| Key | Type | Default | Range / options | Unit | What it does |
|---|---|---|---|---|---|
| `drive` | float | `4.0` | UI 0.1…30; engine clamps 0.01…60 | × | Gain into the curve (d below). |
| `mode` | enum | `"soft"` | `"soft"`, `"hard"`, `"tube"` | — | Transfer curve (below). Any other value = soft. |
| `tone` | float | `20000.0` | UI 200…20000; engine: ≥ 19999 bypasses the filter, below 20 is treated as 20 | Hz | One-pole low-pass after the curve (6 dB/oct). |
| `level` | float | `1.0` | UI 0…2; engine unclamped | linear | Wet output trim. |
| `mix` | float | `1.0` | UI 0…1; engine: ≤ 0 = bypass, ≥ 1 = wet only | — | Dry/wet blend. |
| `cv_depth` | float | `5.0` | UI 0…30 | drive units per CV unit | Scales `drive_cv`; 0 disables it. |

Transfer curves (u = input sample, d = `drive_eff`):

| Mode | Curve | Character |
|---|---|---|
| soft | `tanh(d·u) / tanh(d)` | Symmetric, odd harmonics; full scale in → full scale out; → identity as d → 0. |
| hard | `clamp(d·u, −1, 1)` | Symmetric clip, odd harmonics. **Not normalised:** below d = 1 it is a plain gain of d (drive 0.1 ≈ −20 dB, no clipping). |
| tube | `(tanh(d·u + 0.25) − tanh 0.25) / max(tanh(d + 0.25) − tanh 0.25, tanh(d − 0.25) + tanh 0.25)` | Asymmetric (positive half bends first): adds even harmonics; passes through 0; output within ±1 for \|u\| ≤ 1; followed by a DC blocker (≈3.5 Hz). |

## Behaviour
- Chain: curve (run oversampled) → DC blocker (tube only) → tone low-pass →
  `level` → mix with the 16-sample-delayed dry.
- `drive_cv` is applied per sample (held across each sample's oversampled
  sub-steps).
- **Neutral:** `mix` ≤ 0 returns the input itself, bit for bit, with **no
  latency** — and without advancing any internal state, so raising `mix` off 0
  resumes from stale filter history (a brief glitch) and the output jumps by the
  16-sample latency (flagged).
- At `mix` ≥ 1 the dry tap is still kept current, so lowering `mix` later
  blends the correct (delayed) dry.
- Block-size independent; a single voice row equals mono; rows independent.
  Parameter changes apply at the next block.
- Non-finite input or CV is not scrubbed: it passes as NaN, flushing out after
  a few dozen samples in soft/hard mode with `tone` bypassed, but sticking for
  good once it reaches the tone filter or the tube DC blocker (flagged).

## Node UI
`mode` dropdown; sliders for `drive` (`%.1f`), `tone` (`Hz`), `level`, `mix`;
a drag for `cv_depth` (`drive/unit`).

## Persistence
All parameters are saved. Oversampler, filter and dry-delay memories are
runtime-only.

## Reconstruction notes
- Reference: 4× oversampling with linear-phase low-pass filters (cutoff 0.9 ×
  base Nyquist; together the 16-sample latency) — the folded 5th harmonic of
  a hard-clipped 6 kHz sine sits > 34 dB below the 3rd; tone = one-pole,
  coefficient `1 − e^(−2π·tone/fs)`.
- Pinned: `mix` 0 is bit-exact; tiny soft drive = the input delayed 16
  samples; soft gives odd harmonics only, hard clips flat, tube adds even
  harmonics with no DC; unknown mode = soft; `tone` 20000 is out of circuit;
  `level` scales the wet; the mixed dry is delay-compensated; a constant CV
  equals the static drive; depth 0 disables; extremes stay finite; block-size
  independence; single row = mono.
