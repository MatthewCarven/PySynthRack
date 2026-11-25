# `chaos` — Chaos
> Strange-attractor CV source (Lorenz or Rössler): three coherent, never-repeating, fully deterministic CVs plus a rhythm gate.

| Property | Value |
|---|---|
| Category | Modulation |
| Reference class | `Chaos` — `src/pysynthrack/modules/chaos.py` |
| Reference renderer | `_render_chaos` — `src/pysynthrack/audio/renderers/mod_sources.py` |
| Polyphony | Mono. A voice-buffer `reset` is summed (any voice high counts) |
| Channels | Mono |
| Latency | None |
| External resources | None |

## What it does
A wandering modulation source with structure: it orbits a strange attractor, so
it never repeats yet is fully reproducible from `seed`. `x`, `y` and `z` are three
views of one orbit, so several destinations move coherently. `gate` is the
attractor's own irregular rhythm. Patch `x` and `y` through `cv_to_audio` into a
`scope` in xy mode to see the butterfly.

## Inputs
| Port | Kind | Meaning, range & units | When unpatched |
|---|---|---|---|
| `reset` | gate | A rising edge returns the orbit to its seeded starting point, sample-accurately: the edge sample outputs the start point exactly. | Free-running orbit. |

## Outputs
| Port | Kind | What it carries (range & units) |
|---|---|---|
| `x` | cv | Axis x, normalised and clipped (Behaviour), then mapped to 0…`range` (unipolar) or ±`range` (bipolar). |
| `y` | cv | Axis y, mapped the same way. |
| `z` | cv | Axis z, mapped the same way. |
| `gate` | gate | Lorenz: high while raw x > 0 (x on the upper half of its span): a square that hangs on each wing for an irregular number of orbits. Rössler: high while raw z > 3.0: sparse, irregular spikes. |

## Parameters
| Key | Type | Default | Range / options | Unit | What it does |
|---|---|---|---|---|---|
| `system` | enum | `"lorenz"` | `"lorenz"`, `"rossler"` | — | Which attractor. Any other value acts as `"lorenz"`. |
| `rate` | float | `1.0` | UI 0.01…50; engine clamps 0.01…50 | ≈ orbits per second | Speed of attractor time. |
| `range` | float | `2.0` | UI 0…5; engine unclamped (negative inverts) | CV units | Output span. |
| `bipolar` | bool | `false` | `false`, `true` | — | `false`: 0…`range`. `true`: −`range`…+`range`. |
| `seed` | int | `1` | UI 0…999999; engine reads negatives as 0 | — | Picks the starting point, and with it the whole orbit. Every value, 0 included, is deterministic. |

## Behaviour
- **Systems** (classic constants):

  | System | Equations | Normalisation, (raw − centre)/half-span per axis |
  |---|---|---|
  | lorenz | x′ = 10(y − x); y′ = x(28 − z) − y; z′ = xy − (8/3)z | x: (0, 20); y: (0, 27); z: (25, 25) |
  | rossler | x′ = −y − z; y′ = x + 0.2y; z′ = 0.2 + z(x − 5.7) | x: (0, 12); y: (0, 12); z: (11.5, 11.5) |

  The normalised value n is clipped to ±1. The output is n·`range` (bipolar) or
  (n + 1)/2·`range` (unipolar), so it never leaves the span.
- **Speed.** Attractor time advances `rate` × T per second, with T = 0.76
  (Lorenz) or 6.1 (Rössler): about one orbit per second at `rate` 1. This is
  approximate by nature. A `rate` change continues the orbit at the new speed
  without a jump.
- **Start.** A fresh module starts at its seeded starting point, a point on the
  attractor chosen by `seed`. A change of `seed` or `system` restarts the orbit
  from the new start at the next block, which is a jump.
- **Determinism.** The same seed and the same reset history give the same output
  at every block size, single samples included. The orbit is smooth at CV rate.
- A reset that is already high on the first block fires at sample 0 (§3.2). A
  numerically blown-up state (not expected) silently restarts from the seeded
  start.

## Node UI
Standard controls:
- a `system` dropdown;
- a `rate` drag (0.01…50, `%.2f orbit/s`);
- a `range` drag (0…5);
- a `bipolar` checkbox;
- a `seed` integer drag.

## Persistence
All parameters are saved. The orbit state is runtime-only and is re-derived from
`seed` at the first block, so a reload reproduces the same orbit.

## Reconstruction notes
- Reference: RK4 integration (≤ 0.01 / 0.05 attractor-time units per step),
  evaluated every 16 samples and linearly interpolated; the seeded start is a
  base point plus seeded Gaussian jitter, warmed up for 1000 steps. A port
  reproduces "deterministic per seed", not the reference's exact orbit.
- Invariants pinned by tests:
  - seeded runs are bit-exact;
  - a reset lands exactly on the fresh start;
  - output is bit-exact at blocks of 64 vs 1024 and 1 vs 200;
  - a live seed change equals a fresh render of the new seed;
  - outputs stay within their span over 100 000 samples;
  - the Lorenz gate equals x > 0 in bipolar mode.
