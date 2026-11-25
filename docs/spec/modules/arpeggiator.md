# `arpeggiator` — Arpeggiator
> Collapses held polyphonic notes into a clocked mono 1 V/oct line — five orders, octave passes, latch, optional internal clock.

| Property | Value |
|---|---|
| Category | Modulation |
| Reference class | `Arpeggiator` — `src/pysynthrack/modules/arpeggiator.py` |
| Reference renderer | `_render_arpeggiator` — `src/pysynthrack/audio/renderers/sequencing.py` |
| Polyphony | Voice-aware input, mono output: each voice slot's `gate` and `pitch_cv` are read individually; a voice-slot source on `clock` / `reset` is summed (any voice high reads high) |
| Channels | Mono |
| Latency | None — a step's pitch and gate change on its clock-edge sample |
| External resources | None |

## What it does
The classic hardware arp, patched: feed a polyphonic keyboard's
`pitch_cv` + `gate`, hold a chord, and each clock step plays the next held
note as a mono pitch + gate. A mono pair works too (one held note + `octaves`
= an octave arp). With `clock` unpatched it runs on its own tempo.

## Inputs
| Port | Kind | Meaning, range & units | When unpatched |
|---|---|---|---|
| `pitch_cv` | cv | Per-voice pitch, 1 V/oct. A slot's note is the value at the sample its gate rises (later movement does not retune it). A mono pitch applies to every slot; if it has fewer slots than `gate`, the extra slots read slot 1. | Every note is 0 V (C4). |
| `gate` | gate | Per-voice gates (above 0.5 = held). A slot's rise adds its note; its fall removes it (unless `hold`). A mono gate is one voice. | Nothing is ever held — `gate` out stays 0; unpatching live drops the held set. |
| `clock` | gate | One step per rising edge (tracked across blocks). | The internal clock (`bpm` × `division`) steps instead. |
| `reset` | gate | Rising edge rewinds: the next step plays note 1. With the internal clock it also re-phases it so the reset sample itself is a step (playing note 1). | — |

## Outputs
| Port | Kind | What it carries (range & units) |
|---|---|---|
| `pitch_cv` | cv | Current note, 1 V/oct; held between steps and after the last release (0.0 before the first note). |
| `gate` | gate | High for `gate_len` of the measured step period from each step's edge (see Behaviour). |

## Parameters
| Key | Type | Default | Range / options | Unit | What it does |
|---|---|---|---|---|---|
| `mode` | enum | `"up"` | `"up"`, `"down"`, `"updown"`, `"order"`, `"random"` | — | Note order (see Behaviour). Other values act as `"up"`. |
| `octaves` | int | `1` | 1…4 (UI and engine clamp) | octaves | Passes over the pattern, each one octave (+1 CV unit) higher. |
| `gate_len` | float | `0.5` | 0.05…0.95 (UI and engine clamp) | fraction of the step period | Output note length. |
| `hold` | bool | `false` | — | — | Latch: released notes stay; a press when no key is physically held starts a new chord. |
| `seed` | int | `1` | UI 0…999999; engine: negative → 0, a fractional value truncates, non-numeric → 1 | — | Stream for `random`. A live change re-seeds at once; the position is kept. |
| `bpm` | float | `120.0` | 20…300 (UI and engine clamp) | BPM | Internal clock tempo; ignored while `clock` is patched. |
| `division` | float | `4.0` | 0.25…16 (UI and engine clamp) | steps per beat | Internal clock: `bpm / 60 · division` steps per second (default 8). Ignored while `clock` is patched. |

## Behaviour
- **Held set:** one note per voice slot, stamped in arrival order (a
  re-press is a new arrival). Same-sample order: gate falls, then rises,
  then `reset`, then the clock edge — so a note pressed on a step's sample
  plays in that step.
- **Sequence**, rebuilt from the held set at every step: `up` / `updown` /
  `random` use the notes ascending, `down` descending, `order` by arrival.
  It is repeated over `octaves` passes, each +1 octave (`down` starts from
  the top pass). `updown` then appends the list backwards without repeating
  its endpoints (when it has more than two notes): C E G → C E G E, C E G E…
- **Step:** non-random modes advance position = (position + 1) mod length;
  the position survives rebuilds, so joins and leaves take effect on the
  next step without a jump. `random` picks one uniform entry per step from
  the seeded stream.
- **Rewind** (next step plays note 1) on: a `reset` edge, the held set
  emptying, and a `hold` press-from-silence. With nothing held a clock edge
  plays nothing: pitch holds and no gate starts.
- **hold:** falls don't remove notes; a rise while no slot is physically
  held clears the latch first. Turning `hold` off drops released notes at
  the next block.
- **Gate length:** the step period is the sample count between the last two
  step edges (carried across blocks); each note's gate lasts
  max(1, round(`gate_len` × period)) samples. Before any period is known
  (the very first step) the gate follows the clock's high time instead. A
  step arriving while the previous gate is still high continues it — no low
  sample, no new rising edge (possible when the clock speeds up or is
  swung).
- **Internal clock** (`clock` unpatched): period = round(fs · 60 /
  (`bpm` · `division`)) whole samples, exact and drift-free, high for the
  first floor(period / 2); its first edge is the module's first sample and
  it free-runs whether or not notes are held. A `reset` rise starts a fresh
  period on its sample and forces a step there.
- Block-size independent. Transport Stop/Start keeps held set and position.

## Node UI
Standard parameter controls: `mode` combo, `octaves` slider 1…4, `gate_len`
slider (`step`), `hold` checkbox, `seed` drag 0…999999, `bpm` slider labelled
`bpm (no clock)` (`BPM`), `division` drag labelled `division (no clock)`
(`/beat`).

## Persistence
All parameters are saved. Held set, position, random stream, measured period,
gate countdown and internal-clock phase are runtime-only.

## Reconstruction notes
- `random` draws come from a seeded PCG64 generator (bounded-integer draws);
  exact phrases need the same generator. Sample counts round half-to-even.
- Pinned by tests (held C E G): `up` 0 4 7 0…, `down` 7 4 0 7…, `updown`
  0 4 7 4 0 4 7 4 0; `order` follows arrival not slot; `octaves` 2: up
  0 4 7 12 16 19, down 19 16 12 7 4 0; a leaving note mid-arp gives
  0 4 7 7 0 7…; at fs 1000 the internal clock steps at 0, 125, 250… with a
  62-sample first gate, then `gate_len` 0.2 → 25 samples; `bpm` 97 /
  `division` 3 → exactly 206 samples per step; a patched clock makes
  `bpm` / `division` inert.
