# `bitcrusher` — Bitcrusher
> Lo-fi digital degradation: mid-tread bit-depth quantizer plus aliased sample-and-hold decimation, with jitter, DC filter and dry/wet mix.

| Property | Value |
|---|---|
| Category | Effects |
| Reference class | `Bitcrusher` — `src/pysynthrack/modules/bitcrusher.py` |
| Reference renderer | `_render_bitcrusher` — `src/pysynthrack/audio/renderers/colour.py` |
| Polyphony | Voice-aware on `in` (per-row held sample and DC-filter memory; output takes `in`'s layout). The decimation clock and jitter stream are shared by all rows (same hold boundaries). `bits_cv` and `rate_cv` give one value for every row (block mean over all rows) |
| Channels | Mono |
| Latency | None |
| External resources | None |

## What it does
Two kinds of digital destruction in one box. Bit reduction snaps samples to a
coarse grid (8 bits = grainy hiss, 1–3 bits = buzzy fuzz). Sample-rate
reduction holds every Nth sample with **no** anti-alias filtering, so the
folded-back alias is the sound — early-sampler crunch. Both axes take CV.

## Inputs
| Port | Kind | Meaning, range & units | When unpatched |
|---|---|---|---|
| `in` | audio | Signal to crush. | Output is silence (mono). |
| `bits_cv` | cv | Block-rate, additive: `bits_eff = clamp(round(bits + bits_cv_depth · mean(cv)), 1, 24)`. Non-finite mean → 0. | `bits_eff = clamp(round(bits), 1, 24)`. |
| `rate_cv` | cv | Block-rate, exponential: `rate_eff = clamp(round(rate_div · 2^(rate_cv_depth · mean(cv))), 1, 64)` (exponent clipped ±64; non-finite → 0). | `rate_eff = clamp(round(rate_div), 1, 64)`. |

## Outputs
| Port | Kind | What it carries (range & units) |
|---|---|---|
| `out` | audio | `(1 − mix) · in + mix · wet`, wet = decimated → quantized → (DC-filtered) input. No delay. |

## Parameters
| Key | Type | Default | Range / options | Unit | What it does |
|---|---|---|---|---|---|
| `bits` | int | `24` | 1…24 (engine rounds, ties to even, and clamps) | bits | Word length: `q(x) = round(x · 2^(bits−1)) / 2^(bits−1)` (mid-tread, ties to even, no clipping — 1 bit gives the three levels −1, 0, +1). 24 skips the quantizer. |
| `bits_cv_depth` | float | `1.0` | UI −24…24 | bits per CV unit | Scales `bits_cv`; negative inverts. |
| `rate_div` | int | `1` | 1…64 (engine rounds and clamps) | × | Decimation factor N: each held sample is repeated for N samples. 1 skips decimation. |
| `rate_cv_depth` | float | `1.0` | UI −6…6 | octaves per CV unit | Scales `rate_cv` (±6 spans the whole 1…64 range). |
| `jitter` | float | `0.0` | 0…1 (engine clamps) | — | Random hold-length wobble: each hold lasts `max(1, round(N · (1 + jitter · (2r − 1))))` samples, r uniform in [0, 1). Inert unless N > 1. |
| `mix` | float | `1.0` | 0…1 (engine clamps) | — | Dry/wet. 0 = the input itself. |
| `dc_filter` | bool | `false` | `false`, `true` | — | One-pole DC blocker on the wet: `y[n] = x[n] − x[n−1] + R·y[n−1]`, `R = e^(−2π·20/fs)` (≈20 Hz corner). |

## Behaviour
- Flow: decimate → quantize → DC filter (if on) → mix. (Decimation and
  quantization commute.)
- **Decimation:** sample-and-hold. Without jitter, hold boundaries fall on
  multiples of N of the module's own count of crushed samples, so holds stay
  continuous across block joins. With jitter, boundaries follow a pseudo-random
  stream seeded per module (deterministic for a given module id; restarted if
  the row count changes). A changed N applies from the next block: without
  jitter the holds snap to multiples of the new N on the same count; with
  jitter the boundaries already drawn stand and new holds use the new N.
- CV is read once per block, so modulated crushing steps at block boundaries;
  under a constant CV the output is the same at any block size.
- **Neutral:** `bits_eff` = 24 and `rate_eff` = 1 with `dc_filter` off returns
  the input bit for bit at any `mix`; `mix` = 0 also returns the input bit for
  bit. In both cases no internal state advances (the decimation count pauses).
- CV can wake a neutral crusher (push bits below 24 or N above 1) or neutralise
  it (positive `bits_cv` raises bits back to 24).
- Non-finite input passes through as NaN (and sticks in the DC filter if on);
  non-finite CV reads as 0.

## Node UI
Integer sliders for `bits` (1…24) and `rate_div` (1…64); sliders for
`jitter` and `mix`; drags for `bits_cv_depth` (`bit/unit`) and
`rate_cv_depth` (`oct/unit`); a checkbox for `dc_filter`.

## Persistence
All parameters are saved. The decimation count, held values, jitter stream
and DC-filter memory are runtime-only.

## Reconstruction notes
- Reference: pointwise rounding quantizer, zero-order-hold decimator with no
  filtering, optional first-order DC blocker.
- Pinned: neutral and `mix` 0 bit-exact; quantization step exact and output
  on the grid; exact hold pattern, also across block joins; flat plateaus;
  jitter seeded/reproducible, wobbles hold lengths, inert without
  decimation; DC filter removes offset (off keeps it); mix blends; bits/rate
  CV shift as specified; unpatched CV is a no-op; block-size exact (constant
  or no CV); single row = mono; rows independent; extremes finite.
