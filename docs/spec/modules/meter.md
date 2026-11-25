# `meter` — Meter
> Inline level meter: passes audio through untouched and shows peak, RMS or LUFS-style level per channel.

| Property | Value |
|---|---|
| Category | CV & Utilities |
| Reference class | `Meter` — `src/pysynthrack/modules/meter.py` |
| Reference renderer | `_render_meter` — `src/pysynthrack/audio/renderers/io.py` |
| Polyphony | Shape-transparent: outputs keep the input's voice layout; readings follow the loudest voice |
| Channels | One, or two when `in_r` is patched (metered independently) |
| Latency | None (bit-exact pass-through) |
| External resources | None |

## What it does
A monitoring tap: patch it inline (`source → meter → speaker`) or hang it off
a fan-out cable. Each channel shows a bar on a fixed −90…0 dBFS scale (so any
two meters compare directly) with a peak-hold tick, a clip lamp and a clip
counter. With `in_r` patched it meters a stereo pair, optionally as a linked
master readout.

## Inputs
| Port | Kind | Meaning, range & units | When unpatched |
|---|---|---|---|
| `in` | audio | Signal to meter (left / only channel), any voice layout. | `out` is silent; the bar falls to −inf. |
| `in_r` | audio | Optional right channel; patching it adds a second bar row. | `out_r` is silent, the R row is hidden, no R metering. |

## Outputs
| Port | Kind | What it carries (range & units) |
|---|---|---|
| `out` | audio | `in`, sample-for-sample, same voice layout (silence if unpatched). |
| `out_r` | audio | `in_r`, sample-for-sample (silence if unpatched). |

## Parameters
| Key | Type | Default | Range / options | Unit | What it does |
|---|---|---|---|---|---|
| `release` | float | `0.4` | UI 0.02…2; engine clamps 0.02…4 | s | Fall time: the peak bar (and the hold tick once its hold expires) drops by 20 dB every `release` seconds. Attack is always instant. |
| `mode` | enum | `"peak"` | `"peak"`, `"rms"`, `"lufs_m"`, `"lufs_s"` | — | What the bar shows (below). Any other value behaves as `"peak"`. |
| `stereo_link` | bool | `false` | — | — | With `in_r` patched: share the hold tick, clip lamp and readout across the pair; bars stay per channel. |

## Behaviour
- Every indicator updates once per audio block from the whole block, so short
  transients register between GUI repaints.
- **peak**: block peak `P` = max |sample| over the block and all voices. If
  `P ≥ bar` the bar jumps to `P`; else `bar ← P + (bar − P)·0.1^(frames/(sr·release))`
  (wall-clock fall independent of block size).
- **rms**: block mean-square `m` (per voice; loudest voice), smoothed
  `ms ← m + (ms − m)·e^(−frames/(0.3·sr))`; bar = √ms. A sine reads its
  amplitude −3 dB; a square reads its amplitude.
- **lufs_m / lufs_s**: K-weighting (2nd-order high-pass 38 Hz, Q 0.5, then a
  +4 dB high shelf at 1681 Hz) before the same smoothing with τ = 0.4 s / 3 s;
  reading = −0.691 + 10·log10(ms) LUFS (silent below 1e-18). "LUFS-ish": a
  997 Hz full-scale sine reads ≈ −3 LUFS. Loudest voice.
- The peak bar is tracked in every mode; the rms and LUFS averages only advance
  while their mode is selected (`lufs_m` and `lufs_s` share one average).
- **Peak-hold tick** (peak-driven in every mode): jumps to any block peak at or
  above it, holds 1.5 s, then falls like the peak bar; never below the peak bar.
- **Clip lamp**: lit by any block with a sample |x| ≥ 1.0 (any voice), until
  2.0 s pass without one; a new meter is unlit.
- **Clip counter**: counts events — each unbroken run of samples ≥ 1.0 (any
  voice; a run spanning blocks counts once), per channel; reset on every
  recompile and by clicking the meter row.
- Hold and lamp windows are counted in samples (block-size independent).
- `stereo_link` (with `in_r` patched): tick = louder channel's, lamp = either
  channel's, readout = louder channel (peak / rms) or √(L² + R²) — the energy
  sum — in LUFS modes; the clip tally shows L + R.
- Non-finite input is not scrubbed: a NaN sample freezes the bar at an invalid
  value (drawn full-scale) and an inf freezes bar and tick, until the meter's
  state is discarded.

## Node UI
One 208×16 px row per channel: the bar (−90…0 scale; the same scale in LUFS
modes), a white peak-hold tick, a small clip lamp (dim / bright red), a readout
(`-12.3 dB`, `-14.0 LUFS`; capped at `0.0`; `-inf dB` at or below −90) and a
clip count `xN` (hidden at 0). Clicking a row zeroes the clip counters. The R
row shows only while `in_r` is patched; when linked, the readout and summed
count sit on the L row. Controls: `release` slider 0.02…2 s, `mode` dropdown,
`stereo_link` checkbox.

## Persistence
All parameters are saved. Bar, average, hold, lamp and counter states are
runtime-only (the counters also reset at every compile).

## Reconstruction notes
- K-weighting is two RBJ-cookbook biquads approximating ITU-R BS.1770.
- Invariants pinned by tests: `out` equals `in` exactly (mono and voice);
  disconnected → silence; instant attack to the block's max |x|; the release
  fall is block-size independent and `release` 0 still gives a finite fall; the
  default peak bar follows the peak formula above exactly; voice input reads
  the loudest voice; RMS sine = A/√2; LUFS 997 Hz full-scale within −3.8…−2.6,
  18 dB down reads 18 dB less (±0.3), 60 Hz reads > 2.5 dB lower and 6 kHz
  > 2 dB higher; short-term responds slower; linked LUFS = energy sum, linked
  peak = louder channel; a flat clipped top counts once; the lamp stays lit
  just under 2 s and clears after, at any block size.
