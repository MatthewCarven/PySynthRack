# `adsr` — ADSR
> Gate-driven linear attack/decay/sustain/release envelope, with a velocity input latched at each note's start.

| Property | Value |
|---|---|
| Category | Modulation |
| Reference class | `ADSR` — `src/pysynthrack/modules/adsr.py` |
| Reference renderer | `_render_adsr` — `src/pysynthrack/audio/renderers/mod_sources.py` |
| Polyphony | Voice-aware via `gate`. A voice-buffer gate gives one independent envelope per row, and the output gets the same rows. A mono gate gives one envelope |
| Channels | Mono |
| Latency | None (an edge acts on its own sample) |
| External resources | None |

## What it does
The classic envelope. When the gate goes high the attack starts; the level then
falls to the sustain level and holds while the gate stays high, and falls to zero
when the gate drops. It usually drives `vca.cv` (loudness) or a filter's
`cutoff_cv`. For velocity-sensitive notes, patch `midi_input.velocity_cv` into
`vel`.

## Inputs
| Port | Kind | Meaning, range & units | When unpatched |
|---|---|---|---|
| `gate` | gate | Note on/off. A rising edge starts the attack from the current level; a falling edge starts the release. A voice buffer gives one envelope per row. | No edges. An idle envelope stays at 0. A mono envelope whose gate was high when the cable went releases; a voice-path envelope instead restarts idle at 0 at once (a layout change: voice → mono). |
| `vel` | cv | Multiplier on the whole note (peak, plateau and release). It is read at the gate's rising-edge sample and **latched** until the next rising edge, as `max(0, value)`: NaN reads as 0 and values above 1 are honoured. Voice path: each row latches from its own row, a mono `vel` is shared, a `vel` with fewer rows gives its row 0 to the rows it lacks, and extra `vel` rows are ignored. Mono path: a voice buffer collapses to its loudest row at the edge sample. No depth knob (it is a multiplier). | Exactly 1.0. |

## Outputs
| Port | Kind | What it carries (range & units) |
|---|---|---|
| `cv` | cv | The envelope, 0…v, where v is the latched velocity (1.0 when `vel` is unpatched). Same layout as `gate`. |

## Parameters
| Key | Type | Default | Range / options | Unit | What it does |
|---|---|---|---|---|---|
| `attack` | float | `0.01` | UI 0…5; engine ≥ 0, no upper limit | s | Time of a full rise from 0 to the peak; it sets the attack slope. |
| `decay` | float | `0.1` | UI 0…5; engine ≥ 0, no upper limit | s | Time from the peak down to the sustain level. |
| `sustain` | float | `0.7` | UI 0…1; engine clamps 0…1 | fraction of the peak | Level held while the gate stays high. |
| `release` | float | `0.3` | UI 0…5; engine ≥ 0, no upper limit | s | Time from the level at gate-off down to 0. |

## Behaviour
- Stages run idle (0) → attack → decay → sustain → release → idle, all linear in
  level. With v the note's latched velocity and L the level at stage entry:

  | Stage | Moves | Takes |
  |---|---|---|
  | attack | up at a fixed slope v/`attack` per second, to v | `attack` from 0; (1 − L/v)·`attack` from L |
  | decay | down from v to `sustain`·v | exactly `decay` |
  | sustain | holds `sustain`·v | as long as the gate stays high |
  | release | down to 0 from the level at the falling edge | exactly `release`, from any level and any stage |

- **Retrigger:** a new rising edge in any stage, including release, re-enters
  attack from the current level. There is no click and no reset to 0. A gate that
  stays high across new notes (a summed keyboard gate) does not retrigger.
- **Re-struck softer:** if the level is above the new peak v when the attack
  starts, it falls to v at the full-velocity slope (1/`attack` per second) and
  then decays as normal. A v of 0 on a ringing note fades it out within one
  attack time.
- **Sample timing.** An edge's own sample already takes the first step of its
  stage. The sample on which a stage reaches its target outputs exactly that
  target (v, `sustain`·v or 0), and the next stage starts on the following
  sample. Times are converted to samples with a one-sample minimum, so a 0 s
  stage lasts one sample: with attack 0 the edge sample is already at the peak;
  with release 0 the falling-edge sample is 0.
- **Edits:** `attack`, `decay` and `sustain` take effect at the next block, and a
  `sustain` change moves a held plateau at once. The release slope is fixed at
  the falling edge, so editing `release` does not change a release in progress.
- Gate edges follow the engine rule (§3.2).
- **Voice path:** rows are independent, and each row is bit-identical to the mono
  envelope of the same gate. Changing the row count, or switching between mono
  and voice, restarts every envelope idle at 0.

## Node UI
Standard controls only: drags for `attack` / `decay` / `release` (0…5, `%.3f s`)
and a `sustain` slider (0…1).

## Persistence
All parameters are saved. Stages, levels and latched velocities are runtime-only.

## Reconstruction notes
- Invariants pinned by tests:
  - an unpatched `vel` is bit-identical to `vel` = 1;
  - the output is identical at every block size, including an edge mid-stream;
  - every voice row equals the mono render of its gate;
  - the attack's crossing sample is exactly the peak.
- Reference: a fixed per-sample step, accumulated (a t-second stage lasts
  ⌈t·fs⌉ samples, edge sample included); accumulating reproduces its crossings.
