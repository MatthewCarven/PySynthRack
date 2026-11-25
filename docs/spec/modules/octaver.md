# `octaver` — Octaver
> Analog-style sub-octave generator: zero-crossing flip-flops make −1 and −2 octave squares, envelope-ridden and low-passed under the dry.

| Property | Value |
|---|---|
| Category | Effects |
| Reference class | `Octaver` — `src/pysynthrack/modules/octaver.py` |
| Reference renderer | `_render_octaver` — `src/pysynthrack/audio/renderers/colour.py` |
| Polyphony | Mono: a voice buffer on `in` is summed to mono first; output is mono |
| Channels | Mono |
| Latency | None |
| External resources | None |

## What it does
The Boss OC-2 trick: a lead line in, an instant bass line underneath. Each
rising zero-crossing toggles a flip-flop, giving a square at half the input
frequency; a second flip-flop gives a quarter. The squares follow the input's
own envelope (silence stays silent) and are rounded by `tone`. It tracks
single notes; chords and bright timbres make it stutter, as the hardware does.

## Inputs
| Port | Kind | Meaning, range & units | When unpatched |
|---|---|---|---|
| `in` | audio | Signal to track (monophonic lines track best). | Output is silence; all state is discarded. |

## Outputs
| Port | Kind | What it carries (range & units) |
|---|---|---|
| `out` | audio | `dry · in + LP_tone(env · (sub1 · sq1 + sub2 · sq2))`, where sq1/sq2 are ±1 squares at ½ and ¼ of the input's crossing rate. |

## Parameters
| Key | Type | Default | Range / options | Unit | What it does |
|---|---|---|---|---|---|
| `dry` | float | `1.0` | 0…1 (engine clamps; non-numeric → default) | linear | Dry level. |
| `sub1` | float | `0.5` | 0…1 (engine clamps) | linear | −1 octave square level. |
| `sub2` | float | `0.0` | 0…1 (engine clamps) | linear | −2 octave square level. |
| `tone` | float | `800.0` | 200…2000 (UI and engine clamp) | Hz | One-pole low-pass on the summed subs (coefficient `1 − e^(−2π·tone/fs)`), rounding the square corners. |

## Behaviour
- **Tracking:** a rising crossing is a sample > 0 following a sample ≤ 0
  (across block joins). Flip-flop 1 toggles on each crossing (sq1 = −1 before
  the first, +1 after); flip-flop 2 toggles each time flip-flop 1 goes high.
  No hysteresis: noise around zero makes the subs stutter.
- **Envelope:** an asymmetric one-pole follower of |in| — attack time constant
  5 ms when |in| exceeds the current level, release 50 ms otherwise — so subs
  swell with the note and die away after it stops.
- **Neutral:** `dry` 1 with `sub1` = `sub2` = 0 returns the input bit for bit.
  With both subs at 0 the output is `dry · in`, the tone filter memory is
  cleared, and the flip-flops and follower keep running (re-raising a sub does
  not restart them).
- All state carries across blocks and Stop/Start; block-size independent.
- Non-finite input is not scrubbed: one NaN leaves the sub path (follower
  level) NaN for good while a sub is up (flagged).

## Node UI
Sliders for `dry`, `sub1`, `sub2` (`%.2f`); a drag for `tone` (`%.0f Hz`).

## Persistence
All parameters are saved. Flip-flop states, follower level and filter memory
are runtime-only.

## Reconstruction notes
- Reference: binary-divider flip-flops on zero crossings; the follower is the
  `audio_to_cv` asymmetric one-pole with fixed times.
- Pinned: subs at ½ and ¼ of the input frequency; each sub gain isolates its
  octave; `tone` rounds the square; silence in → silence out with subs up;
  the sub tail releases after the note; dry-only bit-exact; unpatched =
  silence; block-size independent.
