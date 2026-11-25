# `compressor` — Compressor
> Feed-forward soft-knee compressor: peak/RMS detector, external sidechain, threshold CV, make-up, parallel mix and a gain-reduction CV out.

| Property | Value |
|---|---|
| Category | Effects |
| Reference class | `Compressor` — `src/pysynthrack/modules/compressor.py` |
| Reference renderer | `_render_compressor` — `src/pysynthrack/audio/renderers/dynamics.py` |
| Polyphony | Voice-aware on `in` (layout-deciding): each row has its own detector and gain smoother, so voices compress without cross-talk. `sidechain` with a voice-buffer `in`: unpatched → each row keys off its own `in` row; mono or 1-row → shared by every row; same row count → row by row; any other row count → the mean of its rows, shared. With a mono `in`, a voice-buffer `sidechain` is summed. `threshold_cv`: a voice buffer is summed (the house collapse), one value for every row |
| Channels | Mono |
| Latency | None (no lookahead; the dry path in `mix` is undelayed) |
| External resources | None |

## What it does
Turns the loud parts down. When the detector level rises above `threshold`,
the gain drops so that the level above the threshold is divided by `ratio`
(2:1 halves every dB over the line; 20:1 is close to limiting). `attack` and
`release` set how fast the gain follows, `knee` eases compression in around
the threshold, `gain` is make-up, and `mix` blends the dry signal back for
parallel ("New York") compression. Patch another signal into `sidechain` to
duck `in` from it (a kick pumping a pad). `gr` carries the applied gain
reduction as a CV, to duck other modules in lock-step or to meter.

## Inputs
| Port | Kind | Meaning, range & units | When unpatched |
|---|---|---|---|
| `in` | audio | Signal to compress. | Both outputs are silence (`gr` = 0); detector and smoother hold their state. |
| `sidechain` | audio | External detector key: the compressor listens to this but still gain-controls `in`. | Normalled to `in` (ordinary feed-forward compression). |
| `threshold_cv` | cv | Adds `threshold_cv_depth · cv` dB to `threshold`, block mean (engine §3.5: a non-finite mean is ignored). A voice buffer is summed over its rows first. | Threshold = `threshold`. |

## Outputs
| Port | Kind | What it carries (range & units) |
|---|---|---|
| `out` | audio | `(1 − mix) · in + mix · in · g · 10^(gain/20)`, where g ≤ 1 is the applied gain. Same layout as `in`. |
| `gr` | cv | `g − 1`: 0 = no reduction, toward −1 = fully pulled down (6 dB of reduction ≈ −0.5). Excludes make-up and mix. Same layout as `in`. |

## Parameters
| Key | Type | Default | Range / options | Unit | What it does |
|---|---|---|---|---|---|
| `threshold` | float | `-18.0` | UI −60…0; engine unclamped (CV included) | dBFS | Level above which compression starts. |
| `ratio` | float | `2.0` | UI 1…20; engine treats < 1 as 1, no upper limit | :1 | dB over the threshold in : out. 1 = no reduction. |
| `attack` | float | `10.0` | UI 0.1…250; ≤ 0 = instant | ms | Time constant of the reduction deepening (63 % of a step in `attack`). |
| `release` | float | `120.0` | UI 5…2500; ≤ 0 = instant | ms | Time constant of the reduction easing. |
| `knee` | float | `6.0` | UI 0…24; engine treats < 0 as 0 | dB | Soft-knee width centred on the threshold; 0 = hard knee. |
| `gain` | float | `0.0` | UI 0…24; engine unclamped | dB | Make-up gain applied to the compressed (wet) signal. |
| `mix` | float | `1.0` | 0…1 (engine clamps) | — | Dry/wet: 1 = fully compressed, < 1 = parallel compression, 0 = `in` exactly. |
| `detector` | enum | `"rms"` | `"peak"`, `"rms"` | — | `"peak"`: the instantaneous \|key\| each sample. `"rms"`: √ of a one-pole average of key² with a 10 ms time constant. Any other value acts as `"peak"`. |
| `threshold_cv_depth` | float | `12.0` | UI 0…24; engine unclamped | dB per CV unit | Scales `threshold_cv`. 0 disables the input. |

## Behaviour
- **Gain computer**, per sample: L = 20·log10(max(detector, 1e-9)) dBFS,
  over = L − T (T = threshold including CV), s = 1 − 1/ratio, W = knee.
  Target reduction R (dB, ≥ 0):
  - 2·over < −W → R = 0;
  - −W ≤ 2·over ≤ W → R = s · (over + W/2)² / (2W);
  - 2·over > W → R = s · over.

  W = 0 is the hard knee, R = s · max(over, 0). Check values (T −18,
  ratio 4, knee 6): L −21 → 0, −18 → 0.5625, −15 → 2.25, −6 → 9.0 dB.
- **Smoothing** in dB: `r[n] = r[n−1] + c · (R[n] − r[n−1])`,
  `c = 1 − exp(−1 / (τ · fs))`, τ = `attack` when R[n] > r[n−1], else
  `release`. Applied gain `g = 10^(−r/20)`. Detector choice changes what the
  gain reacts to, not how fast it moves.
- A steady sine through `"rms"` settles exactly on the static law (sine peak
  0.6 = −7.4 dB RMS, T −24, ratio 4, knee 0 → 12.4 dB of reduction).
- Power-up: no reduction and an empty RMS average, so the first transient is
  caught at the attack rate.
- **Neutral short-circuit:** `ratio` = 1 and `gain` = 0 and `mix` = 1
  (exactly) → `out` = `in` bit-exact and `gr` = 0, with the detector and
  smoother paused (they resume from their old values when a setting moves).
  `ratio` 1 with make-up applies only the make-up (`gr` stays 0).
- Parameters are read once per block; `threshold_cv` steps at block
  boundaries.
- A change of `in` row count resets the detector and the reduction.
- Non-finite audio is not scrubbed: a NaN/inf sample in the key (`sidechain`
  when patched, otherwise `in`) turns `out` and `gr` NaN from then on, until a
  reset. One in `in` alone, with an external key, spoils only that sample.
- Block-size independent (bit-exact in practice; tests allow 1e-6).

## Node UI
Standard controls: a slider for `threshold` (−60…0 dBFS); drag fields for
`ratio` (shown "n.n:1", 1–20), `attack` (0.1–250 ms) and `release`
(5–2500 ms); sliders for `knee` (0…24 dB), `gain` (0…24 dB) and `mix`; a combo
for `detector`; a drag field for `threshold_cv_depth` (0–24 dB/unit). `gr`
carries the standard CV meter bar.

## Persistence
All parameters are saved. Detector, RMS average and reduction are
runtime-only.

## Reconstruction notes
- Reference: log-domain soft-knee gain computer (the standard
  Giannoulis/Reiss law) with an asymmetric one-pole on the dB reduction.
- Invariants pinned by tests: the analytic knee values above; the reduction
  reaches 63.2 % of a step in `attack` and decays to 36.8 % in `release`
  (within 6 %); neutral is bit-exact with `gr` = 0; `out` = `in · (gr + 1)`
  at `mix` 1, `gain` 0; a loud sidechain ducks a quiet `in` while a silent
  one leaves a hot `in` untouched; one voice row equals mono; a mismatched
  sidechain row count collapses to its mean; blocks of 4096 vs 128 agree.
