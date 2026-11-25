# `shift_random` — Shift Random
> Looping 16-bit shift-register random CV (Turing-machine style): locked loop, slow mutation or random, all seeded.

| Property | Value |
|---|---|
| Category | Modulation |
| Reference class | `ShiftRandom` — `src/pysynthrack/modules/shift_random.py` |
| Reference renderer | `_render_shift_random` — `src/pysynthrack/audio/renderers/mod_sources.py` |
| Polyphony | Mono. Voice-buffer `clock` and `write` inputs are summed (any voice high counts) |
| Channels | Mono |
| Latency | None (outputs change on the clock-edge sample) |
| External resources | None |

## What it does
The generative "melody box". On each clock pulse a 16-bit register rotates. The
bit that recirculates from the loop end can flip with `probability`. The newest
eight bits, read as a byte, give a stepped CV, and the newest bit gives a rhythm
gate. Low `probability` keeps a motif recognisable while it slowly mutates. Follow
with `quantizer` for melodies or `slew` for glides.

## Inputs
| Port | Kind | Meaning, range & units | When unpatched |
|---|---|---|---|
| `clock` | gate | Each rising edge advances the register one step. | No steps; both outputs hold. |
| `write` | gate | Read only at each clock edge: if high there, the incoming bit is forced to 1. | Never forces. |

## Outputs
| Port | Kind | What it carries (range & units) |
|---|---|---|
| `cv` | cv | Byte = bits r0…r7 with r0 (newest) as the most significant bit. Unipolar: `byte/255 · range` (0…`range`). Bipolar: `(2·byte/255 − 1) · range` (±`range`). Held between edges. |
| `gate` | gate | Bit r0: 1 or 0, held between edges. |

## Parameters
| Key | Type | Default | Range / options | Unit | What it does |
|---|---|---|---|---|---|
| `probability` | float | `0.1` | UI 0…1; engine clamps 0…1 | probability | Chance that the recirculating bit is inverted on each step. 0 = locked loop; 0.5 = every new bit a fair coin; 1 = always inverted (Behaviour). |
| `length` | int | `8` | UI 2…16; engine truncates to an integer and clamps 2…16 | steps | Loop length: the bit recirculates from position `length` − 1. |
| `range` | float | `2.0` | UI 0…5; engine unclamped (negative inverts) | CV units | Output span. |
| `bipolar` | bool | `false` | `false`, `true` | — | Centre the CV on 0. |
| `seed` | int | `1` | UI 0…999999; engine reads negatives as 0 | — | The initial register contents and every flip decision. Every value, 0 included, is deterministic. |

## Behaviour
- **Step** at each rising clock edge, on that sample:
  1. in = r[`length` − 1];
  2. one uniform draw u in [0, 1) is taken, always (whatever `probability` is);
     if u < `probability`, invert in;
  3. if `write` is high at that sample, in = 1;
  4. shift every bit one place (r15 is discarded) and set r0 = in.
- **Probability.**
  - 0: the loop of `length` steps repeats forever, once the initial fill has
    shifted out of the byte.
  - 0.5: each new bit is an independent fair coin, fully random.
  - 1: every recirculating bit is inverted. This is a **deterministic** loop of
    2 × `length` steps (the pattern, then its complement), not randomness. Some
    docs say otherwise (flagged).
  - In between, the loop mostly repeats and occasionally mutates.
- **Length.** A change takes effect at the next edge. The register always keeps
  16 bits, so shortening and then lengthening the loop brings back the old tail.
- **Seed.**
  - Contents and draws come from a generator seeded with `seed`, so renders are
    identical run to run and at every block size.
  - A live seed change re-rolls at once: there is a new 16-bit fill, and the
    clock edge memory resets. A clock that is high at that moment counts as a
    rising edge on the next block's first sample, giving one immediate step.
- Clock edges follow the engine rule (§3.2): a clock already high on the first
  block steps at sample 0. While the clock is unpatched the edge memory is frozen.

## Node UI
Standard controls:
- a `probability` slider (0…1);
- a `length` integer slider (2…16);
- a `range` drag (0…5);
- a `bipolar` checkbox;
- a `seed` integer drag.

## Persistence
All parameters are saved. The register, the generator and the edge memory are
runtime-only. The register is refilled from `seed` at the first block, so a
reload reproduces the same sequence.

## Reconstruction notes
- Invariants pinned by tests:
  - probability 0 gives exact period `length`;
  - probability 1 gives a period of 2 × `length` that differs from the plain loop;
  - seeded sequences reproduce;
  - `write` held high fills the register with ones (`cv` = `range`);
  - a clock held high across a block boundary does not retrigger;
  - output is block-size independent.
- Fill and flip draws come from a seeded PCG64 generator; a port reproduces
  "deterministic per seed", not the reference's exact bits.
