# `clock_divider` — Clock Divider
> One clock in, five gates out: ÷2, ÷4, ÷8, a custom ÷n with swing and a ×m multiplier, sharing a downbeat after `reset`.

| Property | Value |
|---|---|
| Category | Modulation |
| Reference class | `ClockDivider` — `src/pysynthrack/modules/clockwork.py` |
| Reference renderer | `_render_clock_divider` — `src/pysynthrack/audio/renderers/clockwork.py` |
| Polyphony | Mono. Voice-slot inputs are summed: `clock` / `reset` read high while any slot is high |
| Channels | Mono |
| Latency | None — gates rise on their clock edge's sample. Late `divn` gates are offset on purpose, and a collision can push a gate one sample late (see Behaviour) |
| External resources | None |

## What it does
Derives slower and faster clocks from one clock. `div2` / `div4` / `div8` are
fixed divisions, `divn` divides by `n` and can swing every second gate, and
`mult` fires `m` evenly spaced gates per incoming period. Every division fires
together on the first edge after `reset`, the downbeat. Typical patch:
sixteenths in, `div4` to a kick, `divn` at `n` 1 with `swing` 0.33 to closed
hats (swung hats from a straight clock), `div8` to open hats, `mult` clocking a
`burst` for ratchets.

## Inputs
| Port | Kind | Meaning, range & units | When unpatched |
|---|---|---|---|
| `clock` | gate | The clock to divide: its rising edges are counted and timed. | Every output stays 0. |
| `reset` | gate | A rising edge makes the **next** clock edge the downbeat (edge 0) and, at that sample, cancels every scheduled or running gate on all five outputs (a first-edge mirror still runs until the clock falls). Processed before `clock` on the same sample, so a reset coincident with a clock edge makes that edge the downbeat. Measured intervals are kept. | Counting runs from the first edge and is never realigned. |

## Outputs
| Port | Kind | What it carries (range & units) |
|---|---|---|
| `div2` | gate | 0/1: a gate on every 2nd clock edge (edges 0, 2, 4… since the reset). |
| `div4` | gate | 0/1: every 4th edge. |
| `div8` | gate | 0/1: every 8th edge. |
| `divn` | gate | 0/1: every `n`-th edge, every second gate delayed by `swing`. |
| `mult` | gate | 0/1: `m` gates per clock interval, one on each edge and `m` − 1 between. |

## Parameters
| Key | Type | Default | Range / options | Unit | What it does |
|---|---|---|---|---|---|
| `n` | int | `3` | UI 1…32; engine truncates, clamps 1…32 (non-numeric → 3) | clock edges | `divn`'s division; 1 = every edge. |
| `m` | int | `2` | UI 2…4; engine truncates, clamps 2…4 (non-numeric → 2) | gates per period | `mult`'s multiplication. |
| `swing` | float | `0.0` | UI 0…0.75; engine clamps 0…0.75 (non-numeric → 0) | fraction of the `divn` period | Delay of every second `divn` gate. 0 = straight; 0.33 ≈ triplet feel; 0.5 = dotted shuffle. |
| `pw` | float | `0.5` | UI 0.05…0.95; engine clamps 0.05…0.95 (non-numeric → 0.5) | fraction of each output's period | Gate width (see Gate lengths). |

## Behaviour
- **Counting.** Clock rising edges are numbered i = 0, 1, 2… from the module's
  first edge or the last `reset`. `div2` / `div4` / `div8` / `divn` fire on
  edge i iff i mod k = 0 (k = 2, 4, 8, `n`), so edge 0 fires them all at once.
  `mult` fires on every edge and ignores the count. Counts are exact over any
  number of edges (1000 edges, `n` 3: 500 / 250 / 125 / 334 gates).
- **Intervals.** I = samples between the two most recent clock edges, I′ = the
  one before; avg = (I + I′) / 2, or I while only one interval exists. On a
  swung clock avg is the straight period; on a steady one it equals I. Never
  cleared: survives `reset` and Stop/Start.
- **First edge.** Before any interval exists (only the module's very first
  edge) every output mirrors the clock: high from the edge while the clock
  stays high.
- **Gate starts.**
  - `div2` / `div4` / `div8` and on-time `divn` gates: the edge sample.
  - `divn` swing: `divn` gates are numbered j = 0, 1, 2… from the last reset.
    When `swing` > 0, odd j start `round(swing · n · I)` samples after their
    edge, I being the real interval that ended at that edge (not avg). Even j,
    the downbeat included, stay on the edge.
  - `mult`: on each edge, `m` gates at `edge + round(k · I / m)`, k = 0…m−1.
    Any not yet started when the next clock edge arrives are dropped, so after
    a tempo change multiplication is off for exactly one period. On a swung
    clock each period is subdivided by the interval just ended: after a long
    interval the later sub-gates overrun the short one and are cut or dropped;
    after a short one they bunch at the start of the long one.
- **Gate lengths**, fixed when the gate is scheduled: `round(pw · k · avg)` for
  `div` k, `round(pw · n · avg)` for `divn`, and `round(pw · I / m)` for `mult`
  (the real interval: it subdivides the period that actually happened); at
  least 1 sample. At 44.1 kHz on the default `clock` (8 Hz), `pw` 0.5: `div2`
  5512, `div4` 11025, `div8` 22050, `divn` (`n` 3) 8269, `mult` 1378. The
  divisions keep exactly these lengths on a 0.3-swung clock too.
- **No merges.** Each gate keeps its own rising edge with at least one low
  sample before it. Three guards, per output:
  1. *Cap.* A gate is shortened to end at least one sample before the output's
     predicted next gate, when that leaves at least 1 sample. Prediction:
     future intervals alternate I′, I, I′, … (all I while only one interval
     exists; exact for a straight or swung clock). The next `div` k / `divn`
     gate is that many predicted intervals after the edge, plus, for `divn`
     when the next gate is a late one, its swing offset (taken off the last
     predicted interval). The next `mult` edge is one predicted interval on.
  2. *Successor cut.* Scheduling a gate at sample S shortens any earlier gate
     of that output to end by S − 2 (dropping it if nothing is left). A gate
     already scheduled at S + 2 or later (a late `divn` gate reaching past an
     on-time one) is kept and the new gate ends a sample before it, so both
     rise where they belong; one at S or S + 1 is replaced.
  3. *Fallback.* A gate due on the current sample while its output was high
     on the previous sample starts one sample later. It catches wrong
     predictions: a tempo change, a reset under a running gate, the first
     intervals of a swung clock (each such gate is at most one sample late).
  Where nothing collides, every length is exactly its formula.
- **Edge detection:** house rule (§3.2); a high first sample counts as an edge.
- Exact and block-size independent: every position is an absolute sample.
  Transport Stop/Start resumes the counts and any pending gates.
- **Neutral settings (exact):** `swing` 0 puts every `divn` gate on its edge; a
  `reset` cable that never rises equals unpatched.

## Node UI
Standard parameter controls only: sliders labelled `n (divn)` (1…32),
`m (mult)` (2…4), `swing (divn, 0.33 = triplet)` (0…0.75, `%.2f`) and
`pw (of period)` (0.05…0.95, `%.2f`).

## Persistence
All four parameters are saved. Edge count, `divn` gate parity, measured
intervals, scheduled gates and edge memory are runtime-only.

## Reconstruction notes
- Roundings are round-half-to-even, and the pinned lengths depend on it:
  0.5 × 2 × 5512.5 = 5512.5 → 5512; the default `mult`'s second gate lands at
  5513 + round(2756.5) = 8269.
- Pinned by tests (fs 1000, 20-sample clock unless noted): division rises at
  exactly i · 20 for i mod k = 0, and the 1000-edge counts above; a reset
  realigns every counter; the second gate at `pw` 0.25 is round(0.25 · k · 20);
  the first gates mirror the clock; `swing` 0.5 at `n` 1 gives `divn` rises
  0, 30, 40, 70, and 0.33 at `n` 2 gives 0, 53, 80; `mult` rises 0, 20, 30,
  40 (`m` 2) and 20, 25, 30, 35 (`m` 4); after a 40 → 20 tempo change the
  sub-gates are back on the new grid within one period; unpatched is silent.
- Pinned guards: on a 26/14 swung clock the division lengths are flat at
  round(pw · k · 20) with no rising edge moved; the real 8 Hz clock at
  `swing` 0.3 gives the 44.1 kHz lengths above; across `pw` 0.5…0.95 ×
  `swing` 0…0.5 × `n` 1/3/4 no gate merges or vanishes, `divn` rises at most
  one sample late in its first three gates and exactly on time after; with
  clock and divider swing both 0.5 at `n` 1 every late gate keeps its place;
  `div4` at `pw` 0.95 with a reset at edge 5 rises at 0, 80, 101; a steady
  clock at `pw` 0.95 keeps round(pw · period) lengths; blocks 64 / 128 / 512 /
  1000 and single samples render identically.
