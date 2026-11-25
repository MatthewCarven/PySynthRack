# `possibility_selector` — Possibility Selector
> Clocked 1-to-4 gate router: each step sends the gate to one output, rests, or picks among a subset by seeded weighted chance.

| Property | Value |
|---|---|
| Category | Modulation |
| Reference class | `PossibilitySelector` — `src/pysynthrack/modules/possibility_selector.py` |
| Reference renderer | `_render_possibility_selector` — `src/pysynthrack/audio/renderers/sequencing.py` |
| Polyphony | Mono. Voice-slot sources on any input are summed (any voice high reads high) |
| Channels | One mono gate in, four mono gate outs |
| Latency | None — a new route applies from its step-edge sample |
| External resources | None |

## What it does
A register of up to 16 **routes**: each step sends the incoming gate to
`out1`…`out4`, is a rest, or is *open* among several outputs, decided when
played. Four drum voices on the outputs make every tick fire *some* drum.
Same take model as `possibility_seq` (whose `gate` into `in` gives a
*whether* × *which* kit).

## Inputs
| Port | Kind | Meaning, range & units | When unpatched |
|---|---|---|---|
| `in` | gate | The gate to route. With `clock` unpatched, `in`'s own rising edges also step the register (route k applies to the k-th hit, whenever it comes). | The `clock` signal itself is routed. With both unpatched every output stays 0. |
| `clock` | gate | One step per rising edge (above 0.5, tracked across blocks); `in` then only says whether anything passes. | `in` steps the register. |
| `reset` | gate | Rising edge rewinds: the next step is step 1. The take is kept. | — (loops freely) |
| `reroll` | gate | Rising edge starts a fresh take for every open step reached from now on; the balance bag empties. | Takes change only by `mode` or a seed change. |

## Outputs
| Port | Kind | What it carries (range & units) |
|---|---|---|
| `out1` | gate | High while the routed signal is high **and** the current step routes to output 1. |
| `out2` | gate | Same for output 2. |
| `out3` | gate | Same for output 3. |
| `out4` | gate | Same for output 4. At most one output is high at a time; all are 0 before the first step and on rest steps. |

## Parameters
| Key | Type | Default | Range / options | Unit | What it does |
|---|---|---|---|---|---|
| `steps` | int | `16` | 1…16 (engine clamps; non-numeric → 16) | steps | Loop length; later steps are parked. |
| `mode` | enum | `"loop"` | `"loop"`, `"latch"`, `"dice"` | — | When open steps decide — exactly as `possibility_seq`. Other values act as `"loop"`. |
| `balanced` | bool | `false` | — | — | Deal fair open steps from a least-used-output bag. |
| `seed` | int | `1` | UI 0…999999; engine: negative → 0, a fractional value truncates, non-numeric → 1 | — | All randomness. A live change re-seeds, discards take and bag, and rewinds to before step 1. |
| `weight1` | float | `1.0` | 0…1 (engine clamps; non-numeric → 1.0) | relative weight | How open steps lean towards `out1`. Decided steps ignore it. |
| `weight2` | float | `1.0` | 0…1 | relative weight | Lean towards `out2`. |
| `weight3` | float | `1.0` | 0…1 | relative weight | Lean towards `out3`. |
| `weight4` | float | `1.0` | 0…1 | relative weight | Lean towards `out4`. |
| `step1_state` | string | `"1"` | `"0"` rest; `"1"`…`"4"` decided; `"?"` any of four; a digit subset such as `"13"` | — | Step 1's candidate outputs. Digit order and repeats don't matter; characters other than 1–4 are ignored; no valid digit = rest. |
| `step2_state` | string | `"?"` | as step 1 | — | Step 2 route. |
| `step3_state` | string | `"3"` | as step 1 | — | Step 3 route. |
| `step4_state` | string | `"?"` | as step 1 | — | Step 4 route. |
| `step5_state` | string | `"2"` | as step 1 | — | Step 5 route. |
| `step6_state` | string | `"?"` | as step 1 | — | Step 6 route. |
| `step7_state` | string | `"3"` | as step 1 | — | Step 7 route. |
| `step8_state` | string | `"?"` | as step 1 | — | Step 8 route. |
| `step9_state` | string | `"1"` | as step 1 | — | Step 9 route. |
| `step10_state` | string | `"?"` | as step 1 | — | Step 10 route. |
| `step11_state` | string | `"3"` | as step 1 | — | Step 11 route. |
| `step12_state` | string | `"?"` | as step 1 | — | Step 12 route. |
| `step13_state` | string | `"2"` | as step 1 | — | Step 13 route. |
| `step14_state` | string | `"?"` | as step 1 | — | Step 14 route. |
| `step15_state` | string | `"3"` | as step 1 | — | Step 15 route. |
| `step16_state` | string | `"?"` | as step 1 | — | Step 16 route (default `1?3?2?3?1?3?2?3?`: 4^8 = 65,536 possible bars). |

## Behaviour
- **Stepping** as `possibility_seq`: next = (current + 1) mod `steps` from
  before step 1; a reduced `steps` wraps modulo the new length; same-sample
  order reset → reroll → step edge; a seed change also resets edge memory,
  so a stepper that is high at that moment steps to step 1 at once.
- **Route per step**, chosen at the step edge: a rest or decided step is read
  live from the parameters; an open step (≥ 2 candidates) is resolved per
  `mode` — once per take in `loop` / `latch` (take discarded on a `loop` wrap,
  a `reroll`, a seed change), afresh every visit in `dice`.
- **Open-step draw** over its candidates, in ascending output order, with
  weights w = clamped `weightK` (if every candidate weighs 0, all count as
  equal). Weighted: draw u uniform in [0, 1) and pick the first candidate
  whose running weight sum exceeds u × total (a zero-weight candidate is
  never picked). Under `balanced`, if all candidate weights are equal: pick
  among the candidates dealt least so far — one → it, no draw; several →
  the one at index floor(u × count). The bag counts deals per output and
  empties like `possibility_seq`'s (with the take; in `dice` only on
  `reroll` or a seed change).
- **Determinism:** draws only on real choices (an open step, unless the bag
  forces it); takes are a pure function of seed and edge history;
  block-size independent.
- **Output timing:** the route holds from its step edge until the next one.
  With `clock` patched, an `in` gate held across a clock edge switches
  output mid-gate on that sample.

## Node UI
A dedicated panel replaces the per-parameter rows:
- `steps` slider (1…16) and `mode` combo; `balanced` checkbox (tooltip) and
  `seed` drag (0…999999); a `? leans to` row of four sliders 0…1
  (`weight1`…`weight4`, tooltip);
- sixteen step cells labelled with the canonical state, coloured by route
  (out1 red, out2 blue, out3 green, out4 purple, rest grey, any open step
  amber, cells past `steps` dimmed), step number beneath. **Click** cycles
  `0 → 1 → 2 → 3 → 4 → ? → 0` (an open subset goes to `0`; a rest or
  unrecognised state to `1`). **Right-click**: four checkboxes `out1`…`out4`
  edit the candidate set and write the canonical string (`"0"` for none,
  ascending digits, `"?"` for all four). Hover text says where the step goes;
- readout: `k ? -> N possible bars` (k = open steps within `steps`, N = the
  product of each active step's number of choices, thousands separators),
  or `no ? -> 1 bar, decided`.

## Persistence
All parameters are saved; state strings are stored as written (the panel
always writes the canonical form). Take, bag, stream, position and edge
memory are runtime-only.

## Reconstruction notes
- Uniform draws come from a seeded PCG64 generator; matching saved takes
  exactly needs the same generator.
- Pinned by tests: a `loop` take equals resolving the steps in order from a
  fresh bag and stream (balanced too); all-zero weights fall back to a fair
  draw; `clock` unpatched routes per hit (hits on ticks 0, 3, 4, 9 → routes
  1, 2, 3, 4); `clock` patched indexes by tick (→ 1, 4, 1, 2); a held `in`
  switches output at each tick; nothing patched is silent.
