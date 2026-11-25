# `euclidean` — Euclidean
> Euclidean rhythm gate: spreads `fills` hits evenly over a `steps`-tick loop, with rotation, an accent layer and CV on the fill count.

| Property | Value |
|---|---|
| Category | Modulation |
| Reference class | `Euclidean` — `src/pysynthrack/modules/clockwork.py` |
| Reference renderer | `_render_euclidean` — `src/pysynthrack/audio/renderers/clockwork.py` |
| Polyphony | Mono. Voice-slot inputs are summed: `clock` / `reset` read high while any slot is high; `fills_cv` is the sum of the slots at the edge sample |
| Channels | Mono |
| Latency | None — a hit's gate rises on the clock edge's own sample |
| External resources | None |

## What it does
The rhythm generator of the clockwork family. Each clock tick advances one step
around a loop of `steps`, and `fills` hits are spread over the loop as evenly as
possible (Euclidean / Bjorklund rhythms: E(3,8) is the tresillo, E(4,16) four on
the floor). Clock it from a `clock` and feed a drum voice from `gate`; `accent`
marks a sparser subset of the hits for a VCA boost or a second envelope. A slow
LFO on `fills_cv` breathes the pattern from sparse to dense.

## Inputs
| Port | Kind | Meaning, range & units | When unpatched |
|---|---|---|---|
| `clock` | gate | Each rising edge advances one step and plays it: a hit fires `gate`, a rest does nothing. The time between edges also sets the hit length. | No steps; both outputs stay 0. |
| `reset` | gate | A rising edge rewinds to before step 1, so the **next** clock edge plays step 1. Processed before `clock` on the same sample, so a reset coincident with a clock edge makes that edge step 1. Does not cut a running gate or forget the measured step length. | Free-running loop. |
| `fills_cv` | cv | Moves the fill count, read at **each clock edge's own sample**: `fills_eff = clamp(fills + round(fills_cv_depth · cv), 0, steps)`; the step being played is decided by the pattern for `fills_eff`. A non-finite value at an edge raises an error in the reference (engine-wide failure, §6.8; flagged): a port should read it as 0. | Fill count is the knob (clamped 0…`steps`). |

## Outputs
| Port | Kind | What it carries (range & units) |
|---|---|---|
| `gate` | gate | 0/1. High from each hit's clock edge for `max(1, round(gate_len · I))` samples, I = the last measured clock interval. On the module's very first clock edge (no interval yet) it mirrors the clock instead: high from the edge while the clock stays high. |
| `accent` | gate | 0/1. Fires only with a hit whose step is also set in the accent layer, with that hit's start and length (mirror included). Normally a subset of `gate`, but see Overlaps. |

## Parameters
| Key | Type | Default | Range / options | Unit | What it does |
|---|---|---|---|---|---|
| `steps` | int | `16` | UI 1…32; engine truncates to an integer, clamps 1…32 | clock ticks | Loop length. |
| `fills` | int | `4` | UI 0…32 (not limited to `steps`); engine clamps the effective count 0…`steps` | hits per loop | Number of hits. 0 = silent; ≥ `steps` = every step. |
| `rotate` | int | `0` | UI 0…31; engine any integer, taken modulo `steps` | steps | Shifts the pattern earlier: step i plays base step (i + `rotate`) mod `steps`. |
| `accent_fills` | int | `0` | UI 0…32; engine clamps 0…`steps` | hits per loop | Fill count of the accent layer (same `steps` and `rotate`; not moved by `fills_cv`). 0 = no accents. |
| `gate_len` | float | `0.5` | UI 0.05…1; engine clamps 0.05…1 (non-numeric → 0.5) | fraction of a step | Hit length as a fraction of the measured clock interval. |
| `fills_cv_depth` | float | `8.0` | UI 0…32; engine unclamped (non-numeric → 8) | fills per CV unit | Scales `fills_cv` (0…1 sweeps eight fills at the default). 0 makes the jack inert; negative inverts. |

A non-numeric `steps`, `fills`, `rotate` or `accent_fills` (hand-edited patch)
raises an error every block in the reference (flagged).

## Behaviour
- **Pattern.** Steps are numbered i = 0…`steps`−1 (i = 0 is step 1). With F the
  effective fill count (knob, or knob + CV, clamped 0…`steps`), base step j is a
  hit iff `(j · F) mod steps < F`, with mod the non-negative remainder; step i
  plays base step `(i + rotate) mod steps`.
  Results: E(3,8) = `10010010` (tresillo), E(4,16) = `1000100010001000`,
  E(5,8) = `10101101` (a rotation of the Bjorklund `10110110`); E(3,8) at
  `rotate` 1 = `00100101`.
- **Step counter.** Starts before step 1, so the first clock edge plays step 1;
  each edge moves to (i + 1) mod `steps`. Changing `steps` keeps the counter:
  the next step is (i + 1) mod the new length.
- **Step length.** I = samples between the two most recent clock edges,
  re-measured on every edge, hit or rest. It is never cleared (it survives
  `reset` and Stop/Start), so the mirror rule applies only to the very first
  edge. Hit length is fixed when the hit fires.
- **Overlaps.** A rest never cuts a running gate. A hit while `gate` is still
  high restarts its length with no low sample in between, so consecutive hits
  merge into one long gate whenever `gate_len · I` reaches the next hit
  (always at `gate_len` 1 on a steady clock). `accent` behaves the same way,
  but only accented hits restart it: when an unaccented hit re-arms `gate`
  shorter (clock speeding up), a running accent can outlast the gate. After a
  clock pause, the first hit's gate lasts `gate_len` × the pause-inclusive
  interval and holds through the following rests (both flagged).
- **Accent layer** = the pattern for `accent_fills` (same `steps`, `rotate`)
  intersected with the hit being played, so there can be fewer accents than
  `accent_fills`: E(4,16) with E(3,16) accents step 1 only.
- **`fills_cv` timing.** Edge-latched per step: only the value at each clock
  edge's sample matters.
- **Edge detection:** house rule (§3.2); a high first sample counts as an edge.
- Exact and block-size independent. Transport Stop/Start resumes the loop where
  it stopped.
- **Neutral settings (exact):** `fills_cv` at depth 0 equals it unpatched (for
  finite CV values: a non-finite one still raises, since 0 × NaN is NaN); a
  `reset` cable that never rises equals unpatched.

## Node UI
Standard parameter controls only: `steps` slider (1…32), `fills` and
`accent_fills` sliders (0…32), `rotate` slider (0…31), `gate_len` slider
(`%.2f step`), `fills_cv_depth` slider labelled `fills_cv_depth (fills/unit)`
(0…32).

## Persistence
All six parameters are saved. Step counter, measured interval, running gate
counts and edge memory are runtime-only.

## Reconstruction notes
- Every rounding is round-half-to-even: `fills_cv_depth · cv` = 0.5 adds 0
  fills and 1.5 adds 2; `gate_len · I` = 0.5 × 5513 = 2756.5 → 2756.
- Use the non-negative (floored) modulo: `rotate` −1 must equal `steps` − 1.
- Pinned by tests: the pattern table (E(3,8) verbatim, E(4,16), E(5,8) a
  Bjorklund rotation, `rotate` 1 = base[(i + 1) mod 8], fills 0 / 8 give none /
  all); the renderer plays the tresillo twice over 16 ticks; reset realigns to
  step 1; `gate_len` 0.5 on a 20-sample step holds 10 samples; block 160 =
  block 16; accents only on hits; `fills_cv` 3 + 8 × 0.25 plays E(5,8); ±5 CV
  gives all / no hits; a CV step mid-loop takes effect at the next tick; depth
  16 × 0.25 from fills 0 gives 4 hits; an empty `fills_cv` cable equals no jack.
- At 44.1 kHz on the default `clock` (8 Hz): the first hit mirrors the clock
  (2757 samples); later hits, all on even edges (I = 5512), hold 2756.
