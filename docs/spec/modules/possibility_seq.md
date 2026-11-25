# `possibility_seq` — Possibility Seq
> Clocked 16-step gate sequencer whose steps are rest, hit or undecided (`?`), resolved by seeded chance per take.

| Property | Value |
|---|---|
| Category | Modulation |
| Reference class | `PossibilitySeq` — `src/pysynthrack/modules/possibility_seq.py` |
| Reference renderer | `_render_possibility_seq` — `src/pysynthrack/audio/renderers/sequencing.py` |
| Polyphony | Mono. Voice-slot sources on any input are summed (any voice high reads high) |
| Channels | Mono |
| Latency | None — the step's gate decision applies from its clock-edge sample |
| External resources | None |

## What it does
A rhythm sequencer with holes in it: each step is `"0"` (rest), `"1"` (hit) or
`"?"` (undecided until played). A pattern with k undecided steps holds 2^k
possible bars; the module plays one per take and can draw fresh takes on a
schedule (`mode`) or on demand (`reroll`). Typical use: clock in, `gate` into
a drum voice. Sibling of `possibility_selector`.

## Inputs
| Port | Kind | Meaning, range & units | When unpatched |
|---|---|---|---|
| `clock` | gate | One step per rising edge (engine §3.2; tracked across blocks). The first edge after start, reset or a seed change plays step 1. | Nothing advances; `gate` stays 0. |
| `reset` | gate | Rising edge rewinds: the next clock plays step 1. The current take is kept (already-resolved `?`s keep their outcome). | Pattern loops freely. |
| `reroll` | gate | Rising edge starts a fresh take: every `?` reached from now on re-resolves, and the balance bag empties. | Takes change only by `mode` or a seed change. |

## Outputs
| Port | Kind | What it carries (range & units) |
|---|---|---|
| `gate` | gate | 1 while the clock input is high **and** the current step fires; else 0 (also 0 before the first step). Pulse width follows the clock's. |

## Parameters
| Key | Type | Default | Range / options | Unit | What it does |
|---|---|---|---|---|---|
| `steps` | int | `16` | 1…16 (engine clamps; non-numeric → 16) | steps | Loop length. Steps past it are parked: not played, not counted. |
| `mode` | enum | `"loop"` | `"loop"`, `"latch"`, `"dice"` | — | When `?`s decide: `loop` = fresh take each time the pattern wraps; `latch` = resolved on first play, held until `reroll` or a seed change; `dice` = every `?` rolls each time it is reached. Other values act as `"loop"`. |
| `balanced` | bool | `false` | — | — | Deal fair `?`s (odds exactly 0.5) from a shuffle-bag instead of flipping coins. |
| `seed` | int | `1` | UI 0…999999; engine: negative → 0, a fractional value truncates, non-numeric → 1 | — | All randomness. A live change re-seeds, discards the take and the bag, and rewinds to before step 1. |
| `step1_state` | enum | `"1"` | `"0"`, `"1"`, `"?"` | — | Rest / hit / undecided. Any other value plays as `"0"`. |
| `step1_p` | float | `0.5` | 0…1 (engine clamps; non-numeric → 0.5) | probability | Odds step 1 fires when its state is `"?"`; ignored otherwise (but kept). |
| `step2_state` | enum | `"?"` | as step 1 | — | Step 2 state. |
| `step2_p` | float | `0.5` | 0…1 | probability | Step 2 odds. |
| `step3_state` | enum | `"1"` | as step 1 | — | Step 3 state. |
| `step3_p` | float | `0.5` | 0…1 | probability | Step 3 odds. |
| `step4_state` | enum | `"0"` | as step 1 | — | Step 4 state. |
| `step4_p` | float | `0.5` | 0…1 | probability | Step 4 odds. |
| `step5_state` | enum | `"1"` | as step 1 | — | Step 5 state. |
| `step5_p` | float | `0.5` | 0…1 | probability | Step 5 odds. |
| `step6_state` | enum | `"?"` | as step 1 | — | Step 6 state. |
| `step6_p` | float | `0.5` | 0…1 | probability | Step 6 odds. |
| `step7_state` | enum | `"1"` | as step 1 | — | Step 7 state. |
| `step7_p` | float | `0.5` | 0…1 | probability | Step 7 odds. |
| `step8_state` | enum | `"0"` | as step 1 | — | Step 8 state. |
| `step8_p` | float | `0.5` | 0…1 | probability | Step 8 odds. |
| `step9_state` | enum | `"1"` | as step 1 | — | Step 9 state. |
| `step9_p` | float | `0.5` | 0…1 | probability | Step 9 odds. |
| `step10_state` | enum | `"?"` | as step 1 | — | Step 10 state. |
| `step10_p` | float | `0.5` | 0…1 | probability | Step 10 odds. |
| `step11_state` | enum | `"1"` | as step 1 | — | Step 11 state. |
| `step11_p` | float | `0.5` | 0…1 | probability | Step 11 odds. |
| `step12_state` | enum | `"0"` | as step 1 | — | Step 12 state. |
| `step12_p` | float | `0.5` | 0…1 | probability | Step 12 odds. |
| `step13_state` | enum | `"1"` | as step 1 | — | Step 13 state. |
| `step13_p` | float | `0.5` | 0…1 | probability | Step 13 odds. |
| `step14_state` | enum | `"?"` | as step 1 | — | Step 14 state. |
| `step14_p` | float | `0.5` | 0…1 | probability | Step 14 odds. |
| `step15_state` | enum | `"1"` | as step 1 | — | Step 15 state. |
| `step15_p` | float | `0.5` | 0…1 | probability | Step 15 odds. |
| `step16_state` | enum | `"0"` | as step 1 | — | Step 16 state (default pattern `1?101?101?101?10`: 16 possible bars). |
| `step16_p` | float | `0.5` | 0…1 | probability | Step 16 odds. |

## Behaviour
- **Stepping:** next = (current + 1) mod `steps`, counted 0-based from
  *before step 1*; no directions. If `steps` is reduced below the current
  step, the next step is (current + 1) mod the new length (it wraps; unlike
  `sequencer` it does not clamp).
- **Resolution** happens at each step's clock edge. `"1"` fires and `"0"`
  rests, read live from the parameters at that edge. A `"?"`:
  - `loop` / `latch`: resolved once per take (remembered per step). The
    take is discarded on a wrap from the last step back to step 1 (`loop`
    only; the first step after start or reset is not a wrap), on a `reroll`
    edge, and on a seed change.
  - `dice`: rolled afresh on every visit.
- **The roll:** fires iff u < p, with u uniform in [0, 1) from the seeded
  stream. Under `balanced` a *fair* `?` (p exactly 0.5) is dealt instead:
  keep counts of rests and hits dealt; if one outcome has been dealt fewer
  times, deal it with no draw; if tied, draw (hit iff u < 0.5). So every
  consecutive pair of fair `?`s in a take gets exactly one hit (16 fair `?`s
  → exactly 8 hits). Weighted `?`s use their own odds and leave the bag
  alone. The bag empties with the take in `loop`/`latch`; in `dice` it
  persists across passes (dealing evenly through time) and empties only on
  `reroll` or a seed change.
- **Determinism:** one uniform draw per `?` resolution, except a balanced
  fair `?` whose outcome the bag forces (no draw). Takes are a pure function
  of the seed and the edge history; block-size independent.
- **Same-sample order:** reset, then reroll, then clock.
- A seed change resets the edge memory too: if the clock is high at that
  moment, the next block's first sample counts as a rising edge and step 1
  plays at once.
- The fire decision is made at the edge; an edit lands at the next step.
  Transport Stop/Start keeps position and take.

## Node UI
A dedicated panel replaces the per-parameter rows:
- row 1: `steps` slider (1…16) and `mode` combo; row 2: `balanced` checkbox
  (tooltip explains the bag) and `seed` drag (0…999999);
- sixteen step cells (buttons labelled `0` / `1` / `?`, step number beneath),
  colour-coded: hit green, rest dark, undecided amber; cells past `steps` are
  greyed. **Click** cycles `0 → 1 → ? → 0` (an unrecognised state → `0`).
  **Right-click** opens the step's odds: a `fires` slider 0…1 (`stepN_p`,
  kept whatever the state). Hover text, e.g.
  `step 3: undecided - fires 20% of takes`;
- readout beneath: `k ? -> N possible bars` (k = `?`s within the first
  `steps` steps, N = 2^k with thousands separators), or
  `no ? -> 1 bar, decided`.

## Persistence
All parameters are saved. The take, bag, stream position, current step and
edge memory are runtime-only.

## Reconstruction notes
- Uniform draws come from a seeded PCG64 generator; matching a saved patch's
  exact takes needs the same generator.
- Pinned by tests: a `loop` take equals resolving the steps in order from a
  fresh bag with a fresh stream; `latch` holds across bars; `reroll` changes
  a latched take; `reset` keeps it; p = 1 / p = 0 are certainties; balanced
  bars always hit their share; renders identical at any block size.
