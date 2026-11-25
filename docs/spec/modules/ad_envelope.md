# `ad_envelope` — AD Envelope
> Fire-and-forget linear attack/decay envelope for percussion: a trigger plays the whole shape, whatever the gate length.

| Property | Value |
|---|---|
| Category | Modulation |
| Reference class | `ADEnvelope` — `src/pysynthrack/modules/ad_envelope.py` |
| Reference renderer | `_render_ad` — `src/pysynthrack/audio/renderers/mod_sources.py` |
| Polyphony | Voice-aware via `trig`. A voice-buffer trigger gives one independent envelope per row, and the output gets the same rows. A mono trigger gives one envelope |
| Channels | Mono |
| Latency | None (an edge acts on its own sample) |
| External resources | None |

## What it does
A two-stage envelope for drums and plucks. A rising edge fires it, and it rises
to 1 and falls back to 0 by itself. There is no sustain stage, so a short clock
pulse and a long held gate give the same hit. For held notes use `adsr`.

## Inputs
| Port | Kind | Meaning, range & units | When unpatched |
|---|---|---|---|
| `trig` | gate | A rising edge (re)starts the attack from the current level. The falling edge and the gate's length are ignored. | No hits. A mono envelope already running completes; a voice-path envelope instead restarts idle at 0 at once (a layout change: voice → mono). |

## Outputs
| Port | Kind | What it carries (range & units) |
|---|---|---|
| `cv` | cv | The envelope, 0…1. Same layout as `trig`. |

## Parameters
| Key | Type | Default | Range / options | Unit | What it does |
|---|---|---|---|---|---|
| `attack` | float | `0.005` | UI 0…5; engine ≥ 0, no upper limit | s | Time of a full rise from 0 to 1; it sets the attack slope. |
| `decay` | float | `0.2` | UI 0…5; engine ≥ 0, no upper limit | s | Time from 1 down to 0. |

## Behaviour
- Stages run idle (0) → attack → decay → idle, both linear.
  - **Attack** rises at a fixed slope of 1/`attack` per second. From 0 it takes
    `attack`; a retrigger from level L takes (1 − L)·`attack`.
  - **Decay** falls at 1/`decay` per second, so it always takes exactly `decay`
    from the top.
- **Retrigger:** a rising edge during decay climbs again from the current level,
  with no click. A rising edge during the attack changes nothing.
- **Sample timing.** The edge sample already takes the first attack step. The
  sample that reaches 1 outputs exactly 1.0, and the decay starts on the next
  sample. The sample that reaches 0 outputs exactly 0.0. Times have a one-sample
  minimum, so with attack 0 the edge sample is 1.0, and with decay 0 the next
  sample is 0.
- Gate edges follow the engine rule (§3.2).
- Parameter edits take effect at the next block, including on a running stage.
  The new slope continues from the current level.
- **Voice path:** rows are independent, and each row is bit-identical to the mono
  envelope of the same trigger. Changing the row count, or switching between mono
  and voice, restarts every envelope idle at 0.

## Node UI
Standard controls only: drags for `attack` / `decay` (0…5, `%.3f s`).

## Persistence
Both parameters are saved. Stage and level are runtime-only.

## Reconstruction notes
- Invariants pinned by tests: a 1-sample trigger and a long gate give identical
  output; a single voice row equals the mono render; split renders equal one
  long render.
- Reference: a fixed per-sample step, accumulated (stages last ⌈t·fs⌉ samples,
  at least 1); accumulating reproduces its crossings.
