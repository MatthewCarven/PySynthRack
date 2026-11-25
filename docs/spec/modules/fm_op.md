# `fm_op` — FM Operator
> One DX-style phase-modulation operator: a sine whose phase is pushed by an audio input, with ratio, index and self-feedback.

| Property | Value |
|---|---|
| Category | Sources |
| Reference class | `FMOperator` — `src/pysynthrack/modules/fm_op.py` |
| Reference renderer | `_render_fm_op` — `src/pysynthrack/audio/renderers/oscillators.py` |
| Polyphony | Voice-aware on all four inputs. Row count = the widest voice-buffer input; mono inputs are shared by every row; a voice buffer with a **different** row count (other than 1) is summed to mono and shared. Output is mono only when every input is mono or unpatched. Each row keeps its own phase and feedback memory |
| Channels | Mono |
| Latency | None |
| External resources | None |

## What it does
The single primitive of DX7-style FM: patch one operator's `out` into
another's `pm` and stack them — two make a bell or bass, three an electric
piano. Each operator takes its own level envelope on `amp_cv`, and
`feedback` turns a lone operator into a bright, saw-like voice.

## Inputs
| Port | Kind | Meaning, range & units | When unpatched |
|---|---|---|---|
| `pitch_cv` | cv | Carrier pitch, per sample, 1 V/oct with 0 V = C4: `f[n] = 261.6256 · 2^cv[n] · ratio_snapped · 2^(fine/1200)`. Not clamped. Ignored while `fixed`. | `f = 261.6256 · ratio_snapped · 2^(fine/1200)`. |
| `pm` | audio | Phase modulator, per sample: adds `index_eff[n] · pm[n]` **radians** to the sine argument. | A pure sine (index and `index_cv` have no effect). |
| `amp_cv` | cv | Output level, linear, per sample: `out = core · cv[n]`. No depth knob. | Unity: the operator outputs a full-scale ±1 sine. |
| `index_cv` | cv | Index modulation, per sample: `index_eff[n] = max(index + index_cv_depth · cv[n], 0)`. Only audible while `pm` is patched. | `index_eff = index` (not floored). |

## Outputs
| Port | Kind | What it carries (range & units) |
|---|---|---|
| `out` | audio | `amp_cv · sin(2π·phase + index_eff·pm + feedback·core_prev)`; within ±1 when `amp_cv` is within ±1. Mono or a voice buffer (Polyphony row). |

## Parameters
| Key | Type | Default | Range / options | Unit | What it does |
|---|---|---|---|---|---|
| `ratio` | float | `1.0` | Snapped to the nearest of `0.25, 0.5, 0.75, 1, 1.5, 2, 2.5, 3, 3.5, 4, 5, 6, 7, 8, 9, 10, 11, 12, 14, 16` (exact ties go to the lower entry; out-of-range values to the nearer end) | × note pitch | Carrier frequency as a multiple of the played pitch. Ignored while `fixed`. |
| `fine` | float | `0.0` | UI ±50; engine unclamped | cents | Detune for beating/thickening. Ignored while `fixed`. |
| `index` | float | `1.0` | UI 0…10; engine unclamped | radians | Peak phase deviation for a full-scale (±1) `pm`: a sine of amplitude A into `pm` gives modulation index β = `index` · A. The brightness control. |
| `index_cv_depth` | float | `1.0` | UI 0…10 | radians per CV unit | Scales `index_cv`; 0 disables it (index exactly `index`). |
| `feedback` | float | `0.0` | UI 0…1; engine clamps 0…1 | — | Self phase-modulation: the previous output sample (before `amp_cv`) times `feedback` is added to the argument, ≈1 radian peak at 1. Brightens toward a saw. |
| `fixed` | bool | `false` | `false`, `true` | — | When on, the carrier runs at constant `freq` and ignores `pitch_cv`, `ratio`, `fine`. |
| `freq` | float | `220.0` | UI 20…20000; engine unclamped | Hz | Fixed-mode carrier frequency (DX "fixed" operators for formant/clang partials). Unused unless `fixed`. |

## Behaviour
- **Phase:** free-running, never reset (there is no gate); per-row phase carries
  across blocks and Stop/Start. A fresh operator starts at phase 0, so with
  nothing patched the first sample is exactly 0. A change of row count restarts
  every row's phase and feedback memory at 0.
- `pitch_cv`, `pm`, `index_cv` and `amp_cv` are all read per sample (true
  audio-rate FM and envelopes). Parameters are read once per block.
- Feedback memory (the last output sample before `amp_cv`) is kept even while
  `feedback` is 0, so turning feedback up continues seamlessly.
- At ratio 1:1, a unit sine into `pm` with `index = I` yields carrier and
  sideband amplitudes equal to the Bessel values J_k(I).
- Block-size independent to within ~1e-6 (feedback engaged or not).
- **Non-finite input:** a NaN/inf `pitch_cv` sample poisons that row's phase
  permanently; with `feedback` > 0 a NaN/inf `pm` (or `index_cv`) sample
  poisons the feedback memory permanently; with `feedback` = 0 it affects only
  that sample (flagged).

## Node UI
`ratio` is a dropdown of the 20 table values (stored as the number); sliders
for `fine` (`ct`), `index` (`rad`) and `feedback`; drags for
`index_cv_depth` (`/unit`) and `freq` (`Hz`); a checkbox for `fixed`. Nothing
is greyed when `fixed` toggles.

## Persistence
All parameters are saved; a hand-edited off-table `ratio` is kept as written
and plays snapped. Phase and feedback memory are runtime-only.

## Reconstruction notes
- Reference = sine-carrier phase modulation with one-sample self-feedback
  (DX7 operator topology), evaluated sample by sample.
- Pinned invariants: unpatched = C4 sine; `fixed` ignores `pitch_cv`; Bessel
  sidebands at 1:1; `index_cv_depth` 0 disables `index_cv`; the effective index
  never goes below 0; `amp_cv` unpatched = unity; one voice row equals mono;
  rows are independent; extremes (index 10, feedback 1, huge `index_cv`) stay
  finite and within ±1; a zero-length block returns an empty mono buffer.
