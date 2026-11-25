# `transient_shaper` — Transient Shaper
> Threshold-free attack/sustain shaper: boosts or cuts onsets and tails independently of level, from a fast/slow follower pair.

| Property | Value |
|---|---|
| Category | Effects |
| Reference class | `TransientShaper` — `src/pysynthrack/modules/transient_shaper.py` |
| Reference renderer | `_render_transient_shaper` — `src/pysynthrack/audio/renderers/dynamics.py` |
| Polyphony | Voice-aware on `in` (layout-deciding): each row has its own followers and gain, so every voice is shaped on its own dynamics |
| Channels | Mono |
| Latency | None |
| External resources | None |

## What it does
Reshapes a sound's dynamic envelope without a threshold. `attack` up gives
every onset more snap (the pluck, the kick's click, the pick); down softens
it. `sustain` up blooms the body and tail (room, ring, decay); down dries
them out, like a gate with no threshold to set. Because it reacts to the
shape of the level, not the level itself, a quiet ghost note is shaped
exactly like a loud accent.

## Inputs
| Port | Kind | Meaning, range & units | When unpatched |
|---|---|---|---|
| `in` | audio | Signal to shape. | Output is silence; followers and gain hold their state. |

## Outputs
| Port | Kind | What it carries (range & units) |
|---|---|---|
| `out` | audio | `in` × the shaping gain; same layout as `in`. |

## Parameters
| Key | Type | Default | Range / options | Unit | What it does |
|---|---|---|---|---|---|
| `attack` | float | `0.0` | UI −1…1; engine unclamped | × 12 dB | Onset gain: +1 approaches +12 dB on transients, −1 approaches −12 dB. Acts only while the fast follower leads the slow one. |
| `sustain` | float | `0.0` | UI −1…1; engine unclamped | × 12 dB | Body/tail gain: ±1 approaches ±12 dB. Acts only while the fast follower trails the slow one. |
| `speed` | enum | `"med"` | `"fast"` (0.5 / 20 ms), `"med"` (2 / 50 ms), `"slow"` (5 / 120 ms) | — | Fast / slow follower time constants: `fast` for tight percussion, `slow` for bass and sustained material. Any other value acts as `"med"`. |

## Behaviour
- **Followers:** two one-poles on |in| with the `speed` time constants,
  identical rising and falling: `e += c · (|x| − e)`,
  `c = 1 − exp(−1 / (τ · fs))`. D = 20·log10(max(fast, 1e-9)) −
  20·log10(max(slow, 1e-9)) dB: positive on onsets, negative on decays, near
  0 on a steady level.
- **Gain:** `gain_dB = 12 · (attack · (1 − e^(−max(D, 0)/4)) +
  sustain · (1 − e^(−max(−D, 0)/4)))`, so 4 dB of follower difference gives
  63 % of the knob's effect. The linear target 10^(gain_dB/20) is smoothed by
  a 2 ms one-pole (identical rising and falling); `out = in × smoothed gain`.
- `attack` has exactly no effect where D ≤ 0 and `sustain` none where D ≥ 0
  (before the 2 ms smoothing), so each knob moves only its own region. A held
  tone converges to unity with a small per-cycle ripple (about ±2 % at
  440 Hz, `med`, attack +1 / sustain −1).
- **Level-invariant:** D is a ratio, so scaling the input by k scales the
  output by k (above the −180 dBFS floor); there is no threshold.
- Power-up: followers at 0, gain 1.
- **Neutral:** `attack` = `sustain` = 0 → `out` = `in` bit-exact at any
  `speed`, with the followers paused (they resume from their old values when
  a knob moves off 0).
- Parameters are read once per block. A change of `in` row count resets the
  followers and gain.
- Non-finite audio is not scrubbed: one NaN/inf sample turns the output NaN
  from then on, until a reset.
- Block-size independent (bit-exact in practice; tests allow 1e-6).

## Node UI
Standard controls only: sliders for `attack` and `sustain` (−1…1) and a combo
for `speed`.

## Persistence
All three parameters are saved. Followers and gain are runtime-only.

## Reconstruction notes
- Reference: fast/slow envelope-follower pair, dB difference split into its
  positive and negative parts, each soft-saturated (1 − e^(−x/4 dB)).
- Invariants pinned by tests: neutral bit-exact at every speed; silence stays
  silence; on a click-plus-tail test signal `attack` ±1 changes the click
  energy (> 2× up, < 0.7× down) while the tail stays within 0.1 %, and
  `sustain` the reverse; `fast` and `slow` shape differently; a copy 20 dB
  quieter is shaped identically (within 1e-4 relative); a steady tone keeps
  its RMS within 1 %; one voice row equals mono and rows shape independently;
  an unknown `speed` renders finite.
