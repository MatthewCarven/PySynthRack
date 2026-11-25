# `cv_scale` — CV Scale
> Attenuverter: multiplies a CV by a fixed factor, to attenuate, amplify or invert it.

| Property | Value |
|---|---|
| Category | CV & Utilities |
| Reference class | `CVScale` — `src/pysynthrack/modules/cvscale.py` |
| Reference renderer | `_render_cv_scale` — `src/pysynthrack/audio/renderers/cv_routing.py` |
| Polyphony | Layout-preserving and stateless: a voice buffer in gives the same rows out, each scaled; mono in gives mono out |
| Channels | Mono |
| Latency | None |
| External resources | None |

## What it does
Trims a modulator's depth: 0.3 tames a full-depth LFO, −1 flips an envelope
so it ducks instead of swells, 2 widens a shy modulator. Follow it with
`cv_offset` to map any modulator into any range.

## Inputs
| Port | Kind | Meaning, range & units | When unpatched |
|---|---|---|---|
| `in` | cv | The CV to scale. | Counts as 0: the output is mono silence. |

## Outputs
| Port | Kind | What it carries (range & units) |
|---|---|---|
| `out` | cv | `in · scale`, per sample. |

## Parameters
| Key | Type | Default | Range / options | Unit | What it does |
|---|---|---|---|---|---|
| `scale` | float | `1.0` | UI drag ±10 (`%.3f`, step 0.01); engine unclamped | × (ratio) | Multiplier: \|scale\| < 1 attenuates, > 1 amplifies, < 0 inverts, 0 gives silence. |

## Behaviour
- **Neutral:** `scale` 1 passes the input through unchanged.
- No state; edits apply at the next block, unramped. Non-finite samples pass
  through.

## Node UI
A `scale` drag field. `out` shows the standard CV meter.

## Persistence
`scale` is saved.

## Reconstruction notes
- Pinned by tests: attenuate, amplify and invert; scale 0 gives silence; an
  unpatched input gives mono zeros; a two-row voice input keeps its rows,
  each scaled; mono stays mono.
