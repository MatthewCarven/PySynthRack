# `constant` — Constant
> A fixed CV level dialled by hand: a patchable DC source with no inputs.

| Property | Value |
|---|---|
| Category | CV & Utilities |
| Reference class | `Constant` — `src/pysynthrack/modules/constant.py` |
| Reference renderer | `_render_constant` — `src/pysynthrack/audio/renderers/cv_routing.py` |
| Polyphony | None: the output is always mono, and voice-aware consumers share it across all their rows |
| Channels | Mono |
| Latency | None |
| External resources | None |

## What it does
The manual knob of a modular. Uses: bias a modulator (into `cv_offset` or
`cv_combiner`), play a fixed pitch (`constant → cv_to_frequency.cv`), set a
steady VCA level, or provide a known test level.

## Inputs
None.

## Outputs
| Port | Kind | What it carries (range & units) |
|---|---|---|
| `out` | cv | `value` on every sample. |

## Parameters
| Key | Type | Default | Range / options | Unit | What it does |
|---|---|---|---|---|---|
| `value` | float | `1.0` | UI drag ±10 (`%.3f`, step 0.01); engine unclamped | CV units | The level emitted. ±1 suits modulation; on a 1 V/oct input, 2.0 means +2 octaves. |

## Behaviour
- Every sample of the block is `value`. An edit applies from the next block,
  as a step with no ramp.
- No state.

## Node UI
A `value` drag field. `out` shows the standard CV meter.

## Persistence
`value` is saved.

## Reconstruction notes
- Pinned by tests: the default emits exactly 1.0, mono; the custom values 0,
  0.5, 2, −1 and −3.25 are emitted exactly; unrelated buffers have no effect.
