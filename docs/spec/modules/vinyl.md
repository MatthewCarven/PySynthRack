# `vinyl` — Vinyl
> Record-surface simulator: seeded dust crackle, 40 Hz bearing rumble and 0.55 Hz (33⅓ rpm) pitch wobble; a noise bed when unpatched.

| Property | Value |
|---|---|
| Category | Effects |
| Reference class | `Vinyl` — `src/pysynthrack/modules/vinyl.py` |
| Reference renderer | `_render_vinyl` — `src/pysynthrack/audio/renderers/colour.py` |
| Polyphony | Mono: a voice buffer on `in` is summed to mono first; output is mono |
| Channels | Mono |
| Latency | None while `wobble` is 0; with `wobble` > 0 the signal rides a swept delay centred on 5 ms (1…9 ms at full wobble), uncompensated |
| External resources | None |

## What it does
`tape`'s scrappy sibling — the record, not the machine. One knob per vice:
`crackle` (dust ticks), `rumble` (turntable bearing) and `wobble`
(once-per-revolution warp). Everything is reproducible per `seed` ("which
pressing"). With nothing patched it is a free surface-noise bed.

## Inputs
| Port | Kind | Meaning, range & units | When unpatched |
|---|---|---|---|
| `in` | audio | The record. | Treated as silence: the output is the crackle + rumble bed alone. |

## Outputs
| Port | Kind | What it carries (range & units) |
|---|---|---|
| `out` | audio | The (wobbled) input plus crackle and rumble. Mono. |

## Parameters
| Key | Type | Default | Range / options | Unit | What it does |
|---|---|---|---|---|---|
| `crackle` | float | `0.3` | 0…1 (engine clamps) | — | Dust: on average `30 · crackle` ticks per second, each of peak `0.35 · crackle · a` (a uniform 0.25…1, random sign). Rate and size both scale. |
| `rumble` | float | `0.2` | 0…1 (engine clamps) | — | Bearing rumble: white noise through a resonant 2-pole low-pass (40 Hz, Q 1.8), × `0.15 · rumble`. |
| `wobble` | float | `0.2` | 0…1 (engine clamps) | — | Pitch wobble at 0.55 Hz: delay = `5 ms + 4 ms · wobble · sin(2π · 0.55 · t)`, ≈ ±24 cents at 1. |
| `seed` | int | `1` | ≥ 0 (UI 0…999999; engine floors at 0, non-numeric → 1) | — | Selects the pressing: the same seed always gives the same dust and rumble. |

## Behaviour
- Order: wobble on the input, then crackle and rumble added (noise is not
  wobbled).
- **Ticks:** each a 4-sample click with taps (0.5, 1.0, −0.4, 0.15) × its
  amplitude, at pseudo-random positions; tick count per 4096-sample window is
  Poisson with mean `30 · crackle · 4096 / fs`.
- **Time base:** noise windows and the wobble phase count samples from the
  module's start (t = 0 at its first block), not from transport start; nothing
  resets on Stop/Start.
- **Neutral:** all three knobs at 0 returns the input bit for bit (the mono
  sum when `in` carries voices); the wobble's input history keeps filling
  meanwhile, so engaging wobble later has signal to read.
- Engaging wobble (0 → > 0) shifts the signal ≈5 ms later — a patch-edit
  moment, not an automation lane. Rumble at 0 clears its filter memory.
- Exactly block-size independent for all three vices; deterministic per seed.

## Node UI
Sliders for `crackle`, `rumble`, `wobble` (`%.2f`); an integer drag for
`seed`.

## Persistence
All parameters are saved. Sample counter, wobble history and rumble filter
memory are runtime-only (the noise itself is regenerated from `seed`).

## Reconstruction notes
- Reference: noise drawn per 4096-sample window (counted from the module's
  start) from a generator keyed by (seed, window index, stream); rumble = RBJ
  low-pass biquad; wobble = linearly interpolated modulated delay. Exact
  sample matching needs the reference generator's values.
- Pinned: all-zero knobs bit-exact; unpatched still emits the bed; seeded
  determinism (a new seed re-rolls); block-size exact with all vices; tick
  count scales with `crackle`; crackle 0 is clean; rumble is low-frequency
  dominant; wobble deviation cycles at 0.55 Hz; wobble 0 leaves pitch alone.
