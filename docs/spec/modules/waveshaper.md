# `waveshaper` — Waveshaper
> Oversampled wavefolder: triangle (hard reflection) or sine fold, with pre-fold symmetry offset, CV-swept fold depth and dry/wet mix.

| Property | Value |
|---|---|
| Category | Effects |
| Reference class | `Waveshaper` — `src/pysynthrack/modules/waveshaper.py` |
| Reference renderer | `_render_waveshaper` — `src/pysynthrack/audio/renderers/colour.py` |
| Polyphony | Voice-aware on `in`: each row is processed independently (own filter memories); output takes `in`'s layout. `fold_cv`: mono or a 1-row voice buffer is shared; any other voice buffer must match `in`'s row count — otherwise (e.g. a 4-row CV into a mono `in`) the render fails (engine-wide silence, §6.8) |
| Channels | Mono |
| Latency | 16 samples whenever `mix` > 0 (wet and the compensated dry alike); 0 at `mix` ≤ 0 |
| External resources | None |

## What it does
A west-coast wavefolder: signal pushed past the rails reflects back toward
zero, and folds again the harder you push. A sine through a rising `fold`
sweeps from pure tone through nasal and brassy to metallic; an LFO on
`fold_cv` gives timbre that breathes. `symmetry` folds the top before the
bottom for even harmonics and growl.

## Inputs
| Port | Kind | Meaning, range & units | When unpatched |
|---|---|---|---|
| `in` | audio | Signal to fold. | Output is silence (mono). |
| `fold_cv` | cv | Per sample: `fold_eff[n] = clamp(fold + cv_depth · cv[n], 0, 32)`. | `fold_eff = clamp(fold, 0, 32)`. |

## Outputs
| Port | Kind | What it carries (range & units) |
|---|---|---|
| `out` | audio | `(1 − mix) · dry(n − 16) + mix · wet`; the fold curves stay within ±1. |

## Parameters
| Key | Type | Default | Range / options | Unit | What it does |
|---|---|---|---|---|---|
| `fold` | float | `1.0` | UI 0…16; engine clamps 0…32 | × | Gain into the folder: 1 = a full-scale signal just reaches the rails; 0 = silence (at full `mix`). |
| `symmetry` | float | `0.0` | UI −1…1; engine unclamped | — | Offset added after the fold gain, before folding: `u = fold_eff · x + symmetry`. Non-zero engages a DC blocker (≈3.5 Hz) on the wet. |
| `mode` | enum | `"triangle"` | `"triangle"`, `"sine"` | — | Fold curve (below). Any other value = triangle. |
| `mix` | float | `1.0` | UI 0…1; engine: ≤ 0 = bypass, ≥ 1 = wet only | — | Dry/wet blend. |
| `cv_depth` | float | `4.0` | UI 0…16 | fold units per CV unit | Scales `fold_cv`; 0 disables it. |

Fold curves (u as above):

| Mode | Curve | Character |
|---|---|---|
| triangle | period-4 triangle function of u: `\|((u − 1) mod 4) − 2\| − 1` — identity for \|u\| ≤ 1, then reflects (1 → 1, 2 → 0, 3 → −1, …) | Bright, creased folds; exact passthrough below the rails. |
| sine | `sin(π/2 · u)` | Rounded folds; gently colours even below the rails. |

## Behaviour
- Chain: fold curve (run oversampled) → DC blocker (only while `symmetry` ≠ 0)
  → mix with the 16-sample-delayed dry.
- `fold_cv` is applied per sample (held across each sample's oversampled
  sub-steps). A centred fold produces odd harmonics only; `symmetry` adds even
  harmonics with no DC at the output.
- Triangle mode at `fold` 1, `symmetry` 0 passes a full-scale signal through
  as the input delayed 16 samples (to within the oversampling filters' ripple).
- **Neutral:** `mix` ≤ 0 returns the input itself, bit for bit, with no
  latency — and without advancing internal state, so raising `mix` off 0
  resumes from stale filter history and the output jumps by the latency
  (flagged with `distortion`).
- Block-size independent; a single voice row equals mono; rows independent.
- Non-finite input or CV is not scrubbed: NaN passes through, flushing within
  a few dozen samples while `symmetry` is 0, but sticking for good once the DC
  blocker is engaged.

## Node UI
`mode` dropdown; sliders for `fold`, `symmetry`, `mix` (`%.2f`); a drag for
`cv_depth` (`fold/unit`).

## Persistence
All parameters are saved. Oversampler, DC-blocker and dry-delay memories are
runtime-only.

## Reconstruction notes
- Same 4× oversampling as `distortion` (16-sample total latency).
- Pinned: `mix` 0 bit-exact; triangle fold 1 = identity delayed; fold 0 =
  silence; fold 6 rich and bounded; sine curve matches `sin(π/2·u)` at low
  fold; unknown mode = triangle; symmetry → even harmonics, DC-blocked;
  centred fold → no even harmonics; constant CV = static fold; depth 0
  disables; block-size independence; single row = mono; extremes finite.
