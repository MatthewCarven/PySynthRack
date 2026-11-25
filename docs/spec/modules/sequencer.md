# `sequencer` — Sequencer
> Clock-driven 16-step pitch + gate sequencer with rests, four run directions, a live reverse gate and seeded random order.

| Property | Value |
|---|---|
| Category | Modulation |
| Reference class | `Sequencer` — `src/pysynthrack/modules/sequencer.py` |
| Reference renderer | `_render_sequencer` — `src/pysynthrack/audio/renderers/sequencing.py` |
| Polyphony | Mono. A voice-slot source on any input is summed across slots (any voice high reads high) |
| Channels | Mono |
| Latency | None — a step's `cv` and `gate` change on the clock-edge sample itself |
| External resources | None |

## What it does
The self-playing centrepiece. Each `clock` pulse advances one step (loop of
up to 16) and outputs that step's pitch as 1 V/oct `cv` plus a `gate` on
enabled steps. `cv` → oscillator `freq_cv`, `gate` → envelope → VCA plays a
melody. Shares its engine and parameter contract with `fader_seq`.

## Inputs
| Port | Kind | Meaning, range & units | When unpatched |
|---|---|---|---|
| `clock` | gate | One step per rising edge (engine §3.2; tracked across blocks). The first edge after start or reset plays the direction's start step. | Nothing advances: `cv` holds (0.0 at start), `gate` stays 0. |
| `reset` | gate | Rising edge rewinds to *before the start*: the next clock plays the start step for the current direction (see Behaviour) and the random stream restarts. `cv` keeps its value; `gate` is 0 until the next clock edge. | Free-running loop. |
| `reverse` | gate | Read **only on the clock-edge sample**: high → that one step is taken in the reversed direction. Stateless — it may rise or fall between any two edges. | Never reversed. |

## Outputs
| Port | Kind | What it carries (range & units) |
|---|---|---|
| `cv` | cv | Current step's pitch, `step{i}_pitch / 12` (1 V/oct, 0 = C4), held from its clock edge until the next edge; 0.0 before the first step. |
| `gate` | gate | 1 while the clock input is high **and** a step is current **and** that step is on; else 0. Pulse width follows the clock's. |

## Parameters
| Key | Type | Default | Range / options | Unit | What it does |
|---|---|---|---|---|---|
| `steps` | int | `8` | 1…16 (UI slider; engine clamps) | steps | Loop length. |
| `direction` | enum | `"forward"` | `"forward"`, `"backward"`, `"pendulum"`, `"random"` | — | Visiting order (see Behaviour). Any other value acts as `"forward"`. |
| `seed` | int | `1` | UI 0…999999; engine: negative → 0, a fractional value truncates, non-numeric → 1 | — | Stream for `random`. A live change restarts the stream from the new seed at the next draw; the position is kept. |
| `step1_pitch` | float | `0.0` | UI −24…24 (whole semitones shown); engine unclamped | st | Pitch of step 1. |
| `step1_on` | bool | `true` | — | — | `false` = rest: the step still takes its clock tick, its gate stays 0. |
| `step2_pitch` | float | `2.0` | as step 1 | st | Pitch of step 2. |
| `step2_on` | bool | `true` | — | — | Step 2 on/rest. |
| `step3_pitch` | float | `4.0` | as step 1 | st | Pitch of step 3. |
| `step3_on` | bool | `true` | — | — | Step 3 on/rest. |
| `step4_pitch` | float | `5.0` | as step 1 | st | Pitch of step 4. |
| `step4_on` | bool | `true` | — | — | Step 4 on/rest. |
| `step5_pitch` | float | `7.0` | as step 1 | st | Pitch of step 5. |
| `step5_on` | bool | `true` | — | — | Step 5 on/rest. |
| `step6_pitch` | float | `9.0` | as step 1 | st | Pitch of step 6. |
| `step6_on` | bool | `true` | — | — | Step 6 on/rest. |
| `step7_pitch` | float | `11.0` | as step 1 | st | Pitch of step 7. |
| `step7_on` | bool | `true` | — | — | Step 7 on/rest. |
| `step8_pitch` | float | `12.0` | as step 1 | st | Pitch of step 8 (defaults 1–8 = C-major scale). |
| `step8_on` | bool | `true` | — | — | Step 8 on/rest. |
| `step9_pitch` | float | `0.0` | as step 1 | st | Pitch of step 9. |
| `step9_on` | bool | `true` | — | — | Step 9 on/rest. |
| `step10_pitch` | float | `0.0` | as step 1 | st | Pitch of step 10. |
| `step10_on` | bool | `true` | — | — | Step 10 on/rest. |
| `step11_pitch` | float | `0.0` | as step 1 | st | Pitch of step 11. |
| `step11_on` | bool | `true` | — | — | Step 11 on/rest. |
| `step12_pitch` | float | `0.0` | as step 1 | st | Pitch of step 12. |
| `step12_on` | bool | `true` | — | — | Step 12 on/rest. |
| `step13_pitch` | float | `0.0` | as step 1 | st | Pitch of step 13. |
| `step13_on` | bool | `true` | — | — | Step 13 on/rest. |
| `step14_pitch` | float | `0.0` | as step 1 | st | Pitch of step 14. |
| `step14_on` | bool | `true` | — | — | Step 14 on/rest. |
| `step15_pitch` | float | `0.0` | as step 1 | st | Pitch of step 15. |
| `step15_on` | bool | `true` | — | — | Step 15 on/rest. |
| `step16_pitch` | float | `0.0` | as step 1 | st | Pitch of step 16. |
| `step16_on` | bool | `true` | — | — | Step 16 on/rest. |

## Behaviour
- **Next-step rule** — current step s (1-based, or *before the start*),
  length N, reverse flag r read at this edge. First, if s > N (N was
  reduced) treat s as N, the step that just played. Then:
  - `forward`: r = 0 → s+1, wrapping N → 1 (start: 1); r = 1 → s−1, wrapping
    1 → N (start: N). Leaves the pendulum heading *up*.
  - `backward`: r = 0 → s−1, wrapping (start: N); r = 1 → s+1, wrapping
    (start: 1). Leaves the heading *down*.
  - `pendulum`: one step in the physical direction = stored heading,
    inverted while r is high; at either end it bounces, so turnaround steps
    play once (N = 5: 1 2 3 4 5 4 3 2 …; N = 2: 1 2 1 2; N = 1: 1 1 1). Start:
    r = 0 → step 1 heading up; r = 1 → step N heading down (the mirror). The
    stored heading is kept in the un-reversed frame (physical XOR r), so a
    flip mid-phrase never jumps and dropping `reverse` after a reversed
    bounce turns it round again.
  - `random`: a uniform draw over 1…N from the seeded stream, one per edge;
    no draw when N = 1; `reverse` ignored (the same draw is consumed).
- Examples: `forward`, 8 steps: 1 2 3 4 | r high: 3 2 1 8 7 | r low: 8 1 2.
  `pendulum`, 5 steps: 1 2 3 | r high: 2 1 2 3 | r low: 2 1 2 3 4.
- **Reset** rewinds to before the start, heading up, and restarts the random
  stream — a reset replays the same random phrase. Reset and clock on one
  sample: the reset is applied first, so the start step plays on that sample.
- **Live edits:** a step's pitch is latched at its clock edge (editing the
  sounding step is heard next time it plays); `stepN_on`, `steps` and
  `direction` are read every block. Switching direction continues from the
  current step with the carried heading (e.g. `backward` → `pendulum` keeps
  descending).
- Block-size independent (random draws happen only at edges). Transport
  Stop/Start keeps the position.

## Node UI
Standard parameter controls: `steps` slider 1…16, `direction` combo, `seed`
drag 0…999999, then each step's pitch drag (−24…24, `st`) and on/off checkbox,
grouped step by step.

## Persistence
All parameters are saved. Current step, pendulum heading, random stream
position, held `cv` and edge memory are runtime-only.

## Reconstruction notes
- `random` draws come from a seeded PCG64 generator (bounded-integer draws);
  reproducing a saved patch's exact random phrase needs the same generator.
- Pinned by tests: three passes at N = 5 per direction (above); the shrink
  rule (forward at step 6, N 8 → 4: next 1 2 3 4; backward at 3: 2 1 4 3);
  `reverse` read on the edge sample only; a `reverse` cable carrying zeros is
  bit-exact with unpatched; `forward` renders match stored reference renders
  bit for bit.
