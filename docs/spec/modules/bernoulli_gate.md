# `bernoulli_gate` — Bernoulli Gate
> Probability switch: each incoming gate goes whole to `out_a` or `out_b` by a seeded coin flip, independent or toggling.

| Property | Value |
|---|---|
| Category | Modulation |
| Reference class | `BernoulliGate` — `src/pysynthrack/modules/clockwork.py` |
| Reference renderer | `_render_bernoulli` — `src/pysynthrack/audio/renderers/clockwork.py` |
| Polyphony | Mono. Voice-slot inputs are summed: `in` reads high while any slot is high, and the summed value is what gets routed; `p_cv` is the sum of the slots at the edge sample |
| Channels | Mono |
| Latency | None — the output samples are the input samples |
| External resources | None |

## What it does
A random router for gates. Every gate arriving at `in` is sent, from its rising
edge until it falls, to `out_a` with probability p, otherwise to `out_b`. The
classic patch: eighth-note hats in, closed hat on A, open hat on B, a low
probability: a hi-hat line that breathes. In `toggle` mode the coin decides
whether to switch outputs instead. Seeded, so a patch recalls its pattern.

## Inputs
| Port | Kind | Meaning, range & units | When unpatched |
|---|---|---|---|
| `in` | gate | The gates to route. Each rising edge takes one decision. The gate's high samples (> 0.5) go to the chosen output with their **values unchanged**, not re-quantised to 1.0 (flagged); samples ≤ 0.5 give 0 on both outputs. | Both outputs 0; no draws are consumed. |
| `p_cv` | cv | Added 1:1 to `probability` at each rising edge's own sample (no depth parameter): `p = clamp(probability + cv, 0, 1)`. A NaN p reads as 0 (flagged); +inf pins p at 1 and −inf at 0. | p = `probability`. |

## Outputs
| Port | Kind | What it carries (range & units) |
|---|---|---|
| `out_a` | gate | The gates routed to A ("heads"); 0 otherwise. |
| `out_b` | gate | The gates routed to B ("tails"); 0 otherwise. |

## Parameters
| Key | Type | Default | Range / options | Unit | What it does |
|---|---|---|---|---|---|
| `probability` | float | `0.5` | UI 0…1; engine accepts any value and clamps p to 0…1 after `p_cv` is added (non-numeric → 0.5) | probability | `independent`: the chance a gate goes to A. `toggle`: the chance a gate switches output. |
| `mode` | enum | `"independent"` | `"independent"`, `"toggle"` | — | `independent`: A iff the draw < p, fresh for every gate. `toggle`: switch output iff the draw < p. Any other value acts as `"independent"`. |
| `seed` | int | `1` | UI 0…999999; engine truncates to an integer, negatives → 0, non-numeric → 1 | — | Seeds the coin. Every value, 0 included, is deterministic. |

## Behaviour
- **One draw per gate.** Each rising edge on `in` takes exactly one uniform draw
  in [0, 1) from the module's generator, whatever p is. The i-th gate since
  (re)seeding always meets the i-th draw, so with one seed, raising p only moves
  gates from B to A (independent mode), and the decisions are identical at
  every block size and run to run.
- **Whole-gate routing.** The decision latches on the edge sample and holds
  until the next rising edge, so a gate is never split: `out_a + out_b` equals
  `in` wherever `in` > 0.5 (for clean 0/1 gates, exactly `in`), and the rising
  edges on A and B add up to those on `in`.
- **Degenerate p.** `independent`: p ≥ 1 puts everything on A, p ≤ 0 on B.
  `toggle`: the module starts on A and the coin is tossed before each gate
  plays, so p = 1 alternates **B, A, B, A…** (first gate on B; flagged) and
  p = 0 keeps everything on A.
- **Seed change** (from the next block): the generator restarts from the new
  seed, the output returns to A and the edge memory is cleared, so a gate held
  high across the change takes a fresh decision at that block's first sample
  and its remainder may move to the other output (flagged).
- **Edge detection:** house rule (§3.2); a high first sample counts as an edge.
- Transport Stop/Start continues the draw stream; it does not restart from the
  seed.
- **Neutral settings (exact):** `p_cv` held at 0 equals unpatched.

## Node UI
Standard parameter controls only: `probability` slider (`%.2f`), `mode`
dropdown, `seed` integer drag (0…999999).

## Persistence
All three parameters are saved. Generator state, current output and edge memory
are runtime-only. A fresh module starts the stream from `seed`, so the same
gate history replays the same decisions.

## Reconstruction notes
- Draws are uniforms from a seeded PCG64 generator. A port guarantees
  "deterministic per seed", not the reference's exact decisions.
- Pinned by tests: p 1 / 0 put every gate on A / B bit-exactly; A + B
  reconstructs `in` exactly and the gate counts partition; the same seed
  reproduces and a different seed differs; `toggle` at p 1 strictly
  alternates; `probability` 0 with `p_cv` +1 sends everything to A; block 32 =
  one whole-signal block.
