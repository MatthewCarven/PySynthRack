# `schmitt` — Schmitt
> CV-to-gate Schmitt trigger: two thresholds with hysteresis turn a wobbly CV into a clean gate.

| Property | Value |
|---|---|
| Category | CV & Utilities |
| Reference class | `Schmitt` — `src/pysynthrack/modules/schmitt.py` |
| Reference renderer | `_render_schmitt` — `src/pysynthrack/audio/renderers/cv_routing.py` |
| Polyphony | Voice-aware. A voice buffer in gives the same rows out, each row holding its own gate state. Mono in gives mono out. A change of row count, or between mono and voice, resets every state to low |
| Channels | Mono |
| Latency | None |
| External resources | None |

## What it does
The cv → gate bridge. An LFO becomes a clock that retriggers an envelope
each cycle; one envelope crossing a level triggers a second one; a follower
CV becomes a crude beat detector. A single threshold would chatter on noise;
the gap between `high` and `low` stops that.

## Inputs
| Port | Kind | Meaning, range & units | When unpatched |
|---|---|---|---|
| `in` | cv | The CV to threshold. | Output is a constant low gate (mono). The held state is kept, not reset. |

## Outputs
| Port | Kind | What it carries (range & units) |
|---|---|---|
| `gate` | gate | 1.0 while set, 0.0 while clear. |

## Parameters
| Key | Type | Default | Range / options | Unit | What it does |
|---|---|---|---|---|---|
| `high` | float | `0.6` | UI 0…1; engine unclamped | CV units | Rising threshold: the gate sets on the first sample with `in` > `high` (strict). |
| `low` | float | `0.4` | UI 0…1; engine uses min(`low`, `high`) | CV units | Falling threshold: the gate clears on the first sample with `in` < `low` (strict). |

## Behaviour
- Per sample: `in` > `high` sets; `in` < `low` clears. Between the two
  thresholds, and exactly at either one, the gate holds its last state. A
  fresh module starts low.
- `low` > `high` collapses to a plain comparator at `high`: it sets above,
  clears below, and holds at exactly `high`.
- State carries across blocks and Stop/Start, so the output is block-size
  exact.
- NaN samples hold the state; +inf sets and −inf clears.
- Re-patching after a gap resumes from the held state, so a CV that lands
  in the band continues the old state.

## Node UI
Sliders for `high` and `low`, 0…1.

## Persistence
Both parameters are saved. Gate states are runtime-only.

## Reconstruction notes
- Pinned by tests: the gate sets on the crossing sample; it stays low inside
  the band before any crossing and holds through wobble inside the band; it
  clears on the falling crossing. Both thresholds are strict (== does
  nothing). State carries across blocks; an inverted pair acts as a
  comparator; unpatched gives constant low. Voice rows cross independently
  with per-row state across blocks, and mono stays mono. An LFO through the
  module retriggers an ADSR.
