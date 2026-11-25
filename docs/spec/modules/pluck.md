# `pluck` — Pluck
> Extended Karplus–Strong plucked string: each trigger plucks a tuned, decaying string, one string per voice slot.

| Property | Value |
|---|---|
| Category | Sources |
| Reference class | `Pluck` — `src/pysynthrack/modules/pluck.py` |
| Reference renderer | `_render_pluck` — `src/pysynthrack/audio/renderers/physical.py` |
| Polyphony | Voice-aware: if `pitch_cv` or `trigger` is a voice buffer, one independent string per slot, as many as the larger slot count of the two; a mono one (or one with fewer slots, from its first slot) is shared by the strings it lacks (engine §5.4). `vel` follows and never sets the count: on a voiced pluck each string latches from its own `vel` slot (the first slot if `vel` has fewer), a mono `vel` is shared, and a voice-buffer `vel` on a mono pluck takes the loudest slot at the edge sample |
| Channels | Mono |
| Latency | None — the pluck sounds from its trigger-edge sample |
| External resources | None |

## What it does
A string you pluck: a short noise burst one pitch period long is fed into a tuned feedback
loop that rings and decays like a guitar or harp string. Each trigger edge plucks at the pitch
on `pitch_cv`; with a polyphonic source in front it has one string per voice slot (16 behind a
`keyboard`). `damping`,
`color` and `position` shape the tone; `vel` makes it touch-sensitive.

## Inputs
| Port | Kind | Meaning, range & units | When unpatched |
|---|---|---|---|
| `pitch_cv` | cv | 1 V/oct, C4 = 0 V: f0 = 261.6256 · 2^cv Hz, clamped 20 Hz…sample-rate/4. Taken from the edge sample at each pluck; between plucks a ringing string follows the block mean. | C4 (261.63 Hz). |
| `trigger` | gate | Each rising edge (crossing above 0.5) plucks, sample-accurately. | No plucks: silence (a string already ringing rings out; with `pitch_cv` also unpatched the module resets to silence at once). |
| `vel` | cv | Burst multiplier `scale = max(0, vel)` from the edge sample, latched for the hit; values above 1 are honoured; ≤ 0 is a silent hit. Also drives `vel_color` / `vel_position`. | 1, and `vel_color` / `vel_position` are inert. |

## Outputs
| Port | Kind | What it carries (range & units) |
|---|---|---|
| `out` | audio | The string(s); same voice layout as `pitch_cv` / `trigger`. Before `level`, a fresh full-velocity pluck peaks ≈ ±0.9 at the defaults and up to ≈ ±1.7 with `color` 1, `damping` 0. |

## Parameters
| Key | Type | Default | Range / options | Unit | What it does |
|---|---|---|---|---|---|
| `decay` | float | `2.0` | 0.1…30 | s | Ring time as a t60 (falls 60 dB in `decay`), the same at every pitch. |
| `damping` | float | `0.5` | 0…1 | — | Loop darkness: 0 = bright and wiry (high partials ring on), 1 = each pass rolls off highs (nylon-ish). |
| `color` | float | `0.7` | 0…1 | — | Exciter spectrum: 0 = heavily lowpassed burst (soft thumb), 1 = raw white noise (hard plectrum). |
| `vel_color` | float | `0.0` | 0…1 | — | Per-hit colour = `clamp(color + vel_color · (vel − 1), 0, 1)`: dulls softer hits; a velocity-1 or unpatched hit is exactly `color`. |
| `position` | float | `0.2` | 0…1 | fraction of the period | Pick-position comb on the burst: the burst minus itself delayed round(position · period) samples. 0 = off; small = near the bridge (bright, nasal); 0.5 = mid-string (even harmonics notched, round). |
| `vel_position` | float | `0.0` | 0…1 | — | Per-hit position = `clamp(position + vel_position · (1 − vel) · (0.5 − position), 0, 1)`: soft hits slide towards mid-string; velocity 1 or unpatched is exactly `position`; `position` 0 stays off. |
| `carry` | bool | `true` | — | — | Keep the string's fractional-delay state through a re-pluck: re-plucks are exact superposition, no step. `false`: every pluck clears that state, an audible step of up to ~50 % of the ring at the re-pluck. |
| `level` | float | `0.5` | UI 0…1; engine applies it unclamped | × (linear) | Output level. |

## Behaviour
- **Re-pluck adds, never replaces:** the new burst is summed into the ringing string (click-free).
  With `carry` on, two hits minus the first hit alone equals the second hit alone (to rounding).
- **Burst:** one pitch period of noise, coloured, combed, zero-mean, peak-normalised to 1, then ×
  `scale`. Only the burst scales with velocity: a soft hit is quieter but rings down identically.
- **Silent hit** (`vel` ≤ 0 or NaN): no burst, no pitch relock, no state clear — the string
  keeps ringing exactly as it was; the hit still counts for noise seeding. A +inf `vel` is not
  guarded: the string goes non-finite.
- **Tuning** lands within ~5 cents from C2 to C6 (fractional delay, with the damping filter's delay
  compensated). The loop gain is set per pitch so `decay` is a true t60; `damping` additionally
  shortens the upper partials.
- **Timing:** the hit's pitch, colour and position are fixed at the edge sample. A ringing string
  re-reads the block-mean pitch at the start of each block that has no pluck (glides and vibrato
  step at block rate). `decay` / `damping` edits reach ringing strings at the next block.
- **Silence:** a string whose block peak (before `level`) falls below 1e-5 in a block with no pluck
  stops — exact zeros from then on, its state cleared, until plucked again.
- **Non-finite pitch** (at the edge or as a block mean) reads as C4.
- **Determinism:** each burst's noise is seeded from (module, voice slot, hit count), so a patch
  renders identically every time and consecutive hits use fresh noise.

## Node UI
Standard controls: `decay` a drag field 0.1…30 s; the 0…1 params sliders; `carry` a tickbox.

## Persistence
All parameters are saved (a patch storing `"carry": false` keeps the clear-on-hit sound). Ring
state and hit counters are runtime-only.

## Reconstruction notes
- Reference: extended Karplus–Strong (damping one-zero `(1 − d/2) + (d/2)·z⁻¹`, allpass fractional
  delay, loop gain `10^(−3·P/(sr·decay))`, P = sr/f0; exciter one-pole coefficient `0.04 + 0.96·color²`).
- Invariants pinned by tests: pitch within 5 cents C2–C6; t60 within 10 %; energy falls with
  `damping`; one slot of a voice-buffer input matches mono; block-size independent at a held pitch; a
  `vel` cable at 1.0 equals no cable exactly; `vel_color` / `vel_position` at velocity 1 equal the
  knob off exactly; `carry` re-plucks superpose exactly.
- Exact noise sequences are a property of the reference's random generator; a port matches the
  statistics, not the samples.
