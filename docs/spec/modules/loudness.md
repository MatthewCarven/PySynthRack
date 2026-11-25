# `loudness` — Loudness
> Equal-loudness contour: bass and treble shelves that bloom as `level` drops, plus manual bass/treble trims.

| Property | Value |
|---|---|
| Category | Filters & EQ |
| Reference class | `Loudness` — `src/pysynthrack/modules/loudness.py` |
| Reference renderer | `_render_loudness` — `src/pysynthrack/audio/renderers/eq_filter.py` |
| Polyphony | Voice-aware on `in` (layout-deciding): each row has its own filter memory. One contour for every row: a voice-buffer `level_cv` is **averaged** over its rows and the block |
| Channels | Mono |
| Latency | None |
| External resources | None |

## What it does
A hi-fi "loudness" control. The ear loses bass and treble at low listening
levels, so as `level` is turned down the module raises a low shelf (120 Hz)
and a high shelf (8 kHz), bass faster than treble, to keep a quiet mix full.
`bass` and `treble` add fixed shelf trims on top. It reshapes the frequency
balance only: `level` does not change the volume, and the midrange stays at
unity.

## Inputs
| Port | Kind | Meaning, range & units | When unpatched |
|---|---|---|---|
| `in` | audio | Signal to shape. | Output is silence; the filter memory is kept and resumes when re-patched. |
| `level_cv` | cv | Adds to the level, block mean over the block and all rows: `level_eff = clamp(level + cv_depth · cv, 0, 1)`. | `level_eff = clamp(level, 0, 1)`. |

## Outputs
| Port | Kind | What it carries (range & units) |
|---|---|---|
| `out` | audio | The contoured signal; same layout as `in`. |

## Parameters
| Key | Type | Default | Range / options | Unit | What it does |
|---|---|---|---|---|---|
| `level` | float | `0.5` | UI 0…1; engine clamps the effective level (after CV) to 0…1 | — | Listening level: 1 = flat, lower = more contour. Not a volume control. |
| `bass` | float | `0.0` | UI −12…12; engine unclamped (the total low-shelf gain is clamped to ±18) | dB | Manual low-shelf trim, added to the automatic boost. |
| `treble` | float | `0.0` | UI −12…12; engine unclamped (the total high-shelf gain is clamped to ±18) | dB | Manual high-shelf trim, added to the automatic boost. |
| `cv_depth` | float | `1.0` | UI 0…2; engine unclamped | level per CV unit | Scales `level_cv`. 0 disables the input. |

## Behaviour
- **Curve:** a low shelf at 120 Hz with gain
  `clamp(12 · (1 − level_eff) + bass, −18, +18)` dB, then a high shelf at
  8 kHz with gain `clamp(7 · (1 − level_eff) + treble, −18, +18)` dB; RBJ
  shelves with slope S = 1 (corners clamped to 20…0.45·fs).
- The default (`level` 0.5) is **not** neutral: lows +6 dB, highs +3.5 dB.
  `level_eff` 1 with both trims at 0 is a bit-exact passthrough.
- 1 kHz stays within ±0.5 dB at any level; at `level` 0, 60 Hz is boosted
  more than 8 dB and 12 kHz more than 3 dB (but less than the bass).
- `level_cv` is read once per block (block mean, engine §3.5; a non-finite
  mean is "no modulation"), so the contour steps at block boundaries; a −1 CV
  at depth 1 from `level` 1 gives the full contour. Changes keep the filter
  memory.
- A change of `in` layout clears the memory. Non-finite input is not
  scrubbed: one NaN/inf sample turns the output NaN from then on, until the
  memory is cleared.
- Block-size independent (bit-exact in practice) at constant settings.

## Node UI
Standard controls only: sliders for `level` (0…1), `bass` and `treble`
(−12…12 dB), and a drag field for `cv_depth` (labelled "lvl/unit", 0–2).

## Persistence
All four parameters are saved. Filter memory is runtime-only.

## Reconstruction notes
- Reference: two RBJ cookbook shelving biquads in series (direct form I);
  `tilt_eq` reuses the same shelf pair.
- Invariants pinned by tests: `level` 1 with no trims returns the input
  bit-exact; bass boost grows monotonically as `level` falls; treble boost
  is smaller than bass boost; a 6 dB trim adds over 4 dB at its end and
  under 0.5 dB at the other; one voice row equals the mono render.
