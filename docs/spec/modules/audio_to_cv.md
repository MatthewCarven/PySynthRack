# `audio_to_cv` — Audio To CV
> Envelope follower: rectifies audio and smooths it, with separate attack and release, into a CV that tracks loudness.

| Property | Value |
|---|---|
| Category | CV & Utilities |
| Reference class | `AudioToCV` — `src/pysynthrack/modules/audiotocv.py` |
| Reference renderer | `_render_audio_to_cv` — `src/pysynthrack/audio/renderers/cv_routing.py` |
| Polyphony | Voice-aware. A voice buffer in gives the same rows out, with one follower per row. Mono in gives mono out. A change of row count, or between mono and voice, resets every follower level to 0 |
| Channels | Mono |
| Latency | None (the smoothing lag is the time constants themselves) |
| External resources | None |

## What it does
Lets audio drive modulation. A kick ducks a pad (follower → `vca.cv`), a
crossover band shapes a synth's level, a filter opens on its own loudness
(the "self-wah": `filter.out → audio_to_cv → filter.cutoff_cv`, a loop that
closes one block late).

## Inputs
| Port | Kind | Meaning, range & units | When unpatched |
|---|---|---|---|
| `in` | audio | Signal to follow; only its magnitude matters. | Output is mono silence. The follower level is **kept**, not reset, so re-patching resumes from it. |

## Outputs
| Port | Kind | What it carries (range & units) |
|---|---|---|
| `cv` | cv | `gain · level`. The level is ≥ 0, on the scale of the input's peak magnitude (~0…1 for normal audio). |

## Parameters
| Key | Type | Default | Range / options | Unit | What it does |
|---|---|---|---|---|---|
| `attack_ms` | float | `5.0` | UI 0.1…500. Engine: no upper limit; ≤ 0 = instant | ms | Rise time constant: a step up reaches ~63 % in one `attack_ms`. |
| `release_ms` | float | `100.0` | UI 1…2000. Engine: no upper limit; ≤ 0 = instant | ms | Fall time constant toward a quieter input. |
| `gain` | float | `1.0` | UI 0…2; engine unclamped (negative values give a negative CV) | linear | Output scale. |

## Behaviour
- **Follower**, per sample, with t = |in[n]|:
  `level[n] = level[n−1] + c · (t − level[n−1])`.
  c is the attack coefficient when t > level[n−1], otherwise the release
  coefficient. Each coefficient is `1 − exp(−1 / (τ · fs))`, with
  τ = time in seconds; 0 ms or less gives c = 1, an instant jump.
- A fresh follower starts at level 0. State carries across blocks and
  Stop/Start, and the output is block-size independent, single-sample blocks
  included (bit-exact in practice; tests allow 1e-6).
- No clamp on the output other than `gain`'s scale.
- **Non-finite input (flagged):** one NaN or ±inf sample makes the level NaN
  and it **stays NaN for good**: every later output is NaN until the follower
  is reset by a layout change or by removing the module. Downstream
  block-mean CV readers treat it as 0; per-sample consumers pass NaN on. A
  port should scrub the input (or the level) instead.

## Node UI
Drags for `attack_ms` (`%.1f ms`) and `release_ms` (`%.0f ms`); a `gain`
slider, 0…2. `cv` shows the standard CV meter.

## Persistence
All parameters are saved. Follower levels are runtime-only.

## Reconstruction notes
- Reference: rectifier plus asymmetric one-pole smoother (the same follower
  serves the dynamics modules).
- Pinned by tests: silence stays silent; unpatched gives silence; a unit
  step reaches 60–66 % after one `attack_ms`; release decays toward 0;
  `gain` scales; negative audio is rectified. Voice input gives voice output
  with per-row levels carried across blocks, and mono ↔ voice switches
  re-initialise cleanly. Block-split renders, including single-sample
  blocks, match one whole-block render to within 1e-6, for many
  attack/release pairs and signals; an instant attack (0 ms) follows the
  same law.
