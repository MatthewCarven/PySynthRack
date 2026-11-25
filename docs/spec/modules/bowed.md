# `bowed` — Bowed
> Bowed-string physical model: the note sustains while the gate is held, with bow pressure and bow speed as playable controls.

| Property | Value |
|---|---|
| Category | Sources |
| Reference class | `Bowed` — `src/pysynthrack/modules/bowed.py` |
| Reference renderer | `_render_bowed` — `src/pysynthrack/audio/renderers/physical.py` |
| Polyphony | Voice-aware on `pitch_cv` / `gate`: one independent string per slot, as many as the larger slot count of the two; a mono one (or one with fewer slots, from its first slot) is shared by the strings it lacks (engine §5.4). `pressure_cv` / `velocity_cv` are mono: a voice-buffer cable is summed over its slots, and the result is shared by every string |
| Channels | Mono |
| Latency | None (the note takes time to speak, set by `attack` and the bow) |
| External resources | None |

## What it does
A string kept moving by a bow for as long as `gate` is high: a cello line, a viola drone, a
scraped bass — and, pressed too hard, the squeal and crunch of a real bow. `velocity` (bow
speed) is mostly loudness; `pressure` (bow force) moves the tone from airy and whistly through
the full tone to raw and scratchy. `position`, `damping` and `body` shape the colour.

## Inputs
| Port | Kind | Meaning, range & units | When unpatched |
|---|---|---|---|
| `pitch_cv` | cv | 1 V/oct, C4 = 0 V: f0 = 261.6256 · 2^cv Hz, clamped 30…2000 Hz. Read once per block: the value at the block's last rising gate edge if there is one, else the block mean. | C4 (261.63 Hz). |
| `gate` | gate | Bow on the string while high (above 0.5): the rising edge starts the `attack` ramp, the falling edge the `release` ramp. Per voice. | No bowing: silence (a sounding string releases and rings out; with `pitch_cv` also unpatched the module resets to silence at once). |
| `pressure_cv` | cv | Per sample: effective pressure = `clamp(pressure + cv_depth · cv, 0, 1)`. | Pressure is `pressure`. |
| `velocity_cv` | cv | Per sample: effective bow speed = `clamp(velocity + cv_depth · cv, 0, 1)`. | Speed is `velocity`. |

## Outputs
| Port | Kind | What it carries (range & units) |
|---|---|---|
| `out` | audio | The wave arriving at the bridge, through the body mix, × 2 × `level`. Peaks stay under 1.0 at the defaults. Same voice layout as `pitch_cv` / `gate`. |

## Parameters
| Key | Type | Default | Range / options | Unit | What it does |
|---|---|---|---|---|---|
| `pressure` | float | `0.5` | 0…1 | — | Bow force: light = airy, slips early; medium = full tone; heavy = raw, scratchy and louder; heavy + fast = crunch. |
| `velocity` | float | `0.6` | 0…1 | — | Bow speed: loudness (monotonic) and how quickly the note speaks. |
| `position` | float | `0.127` | 0.05…0.5 | fraction of the string, from the bridge | 0.05–0.1 bright and nasal; 0.3+ soft and hollow (sul tasto); 0.5 cancels the even harmonics. |
| `attack` | float | `0.05` | 0.001…10 | s | Linear bow-landing ramp after the gate rises. |
| `release` | float | `0.15` | 0.001…10 | s | Linear bow-lifting ramp after the gate falls; the string then rings down on its own losses (quickly). |
| `damping` | float | `0.5` | 0…1 | — | String losses: higher = darker (monotonic). |
| `body` | float | `0.5` | 0…1 | — | Body-resonance mix: 0 = the raw bridge wave (sawtooth-like), 1 = fully through the body bank (air mode ≈ 275 Hz, wood modes ≈ 460 / 550 Hz, bridge hill ≈ 1.1 / 2.2 kHz). Level-matched; does not move the pitch. |
| `cv_depth` | float | `1.0` | UI 0…4; engine clamps −10…10 | units per CV unit | Scales both `pressure_cv` and `velocity_cv`. |
| `level` | float | `0.5` | 0…1 | × (linear) | Output level (after a fixed ×2). |

## Behaviour
- **Bow envelope:** counted in samples from the gate edges — rises linearly 0 → 1 over `attack`;
  on a fall, ramps from wherever it is to 0 over `release`. Re-bowing during the release resumes
  the attack from the current level, so nothing jumps. The bow speed is the (CV-modulated)
  velocity × this envelope.
- **Voices** start only on a rising edge; a slot whose gate has been low from the start outputs
  exact zeros. After the bow lifts, a string whose envelope is 0 and whose block peak has fallen
  below 1e-5 (before `level`) stops: exact zeros, state cleared.
- **Pitch** changes take effect at block boundaries, so glides and vibrato on `pitch_cv` step at
  block rate. Tuning is within ±10 cents C2…C6 at the defaults; very hard pressure or extreme
  damping bends the note, as on a real string. Non-finite pitch reads as C4.
- **Controls:** `pressure_cv` / `velocity_cv` act per sample; all knob edits apply from the next
  block.
- **NaN:** a NaN sample on `pressure_cv` or `velocity_cv` is not filtered out — it turns every
  sounding string's output into NaN permanently (±inf merely pins the control at its rail).
- Renders are block-size independent at constant pitch.

## Node UI
Standard controls: 0…1 sliders; `position` slider labelled "position (of string)" 0.05…0.5;
`attack` / `release` drag fields 0.001…10 s; `cv_depth` drag 0…4 "lvl/unit".

## Persistence
All parameters are saved. String state and envelopes are runtime-only.

## Reconstruction notes
- Reference: STK-style digital-waveguide bowed string with the STK bow table (pressure → table
  slope 5 → 1, velocity → peak bow speed 0.03 → 0.23); body = five parallel bandpasses.
- Invariants pinned by tests: a held note sustains (bounded, < 1.0) at the defaults; pitch within
  ±10 cents C2–C6; lifting the bow ends in exact zeros; re-bowing in the release has no jump; one
  slot of a voice-buffer input matches mono; block-size independent at constant pitch.
- Quirk: the reference re-initialises every string whenever the block length changes between
  calls (a held note restarts from silence). The engine renders a fixed block size, so this is
  latent; a port should keep state across block-length changes (engine §6.1).
