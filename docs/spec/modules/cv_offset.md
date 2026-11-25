# `cv_offset` — CV Offset
> Adds a fixed DC level to a CV, re-centring a modulator. Unpatched, it emits the offset as a constant.

| Property | Value |
|---|---|
| Category | CV & Utilities |
| Reference class | `CVOffset` — `src/pysynthrack/modules/cvoffset.py` |
| Reference renderer | `_render_cv_offset` — `src/pysynthrack/audio/renderers/cv_routing.py` |
| Polyphony | Layout-preserving and stateless: a voice buffer in gives the same rows out, each offset by the same amount; mono in gives mono out |
| Channels | Mono |
| Latency | None |
| External resources | None |

## What it does
Slides a CV up or down. A ±1 LFO with `offset` 1 becomes 0…2, a VCA level
that never goes negative. Use it to bias a cutoff CV, or after `cv_scale`
for a full affine map (`in · scale + offset`).

## Inputs
| Port | Kind | Meaning, range & units | When unpatched |
|---|---|---|---|
| `in` | cv | The CV to shift. | Counts as 0: the output is a constant `offset` (mono), a quick stand-in for `constant`. |

## Outputs
| Port | Kind | What it carries (range & units) |
|---|---|---|
| `out` | cv | `in + offset`, per sample. |

## Parameters
| Key | Type | Default | Range / options | Unit | What it does |
|---|---|---|---|---|---|
| `offset` | float | `0.0` | UI drag ±10 (`%.3f`, step 0.01); engine unclamped | CV units | Level added to every sample. On a pitch input, 1.0 is +1 octave. |

## Behaviour
- **Neutral:** `offset` 0 passes the input through unchanged.
- No state; edits apply at the next block, unramped. Non-finite samples pass
  through.

## Node UI
An `offset` drag field. `out` shows the standard CV meter.

## Persistence
`offset` is saved.

## Reconstruction notes
- Pinned by tests: adds positive and negative offsets; 0 is transparent; an
  unpatched input gives the constant offset (mono); a voice input keeps its
  rows with the offset applied to each; mono stays mono. Integration test:
  a ±1 LFO → `cv_scale` 0.5 → `cv_offset` 0.5 stays within 0…1, centred
  on 0.5.
