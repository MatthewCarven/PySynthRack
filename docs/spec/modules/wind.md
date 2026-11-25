# `wind` — Wind
> Blown-pipe physical model (flute jet or clarinet reed): the note sounds while the gate is held, breath playable per sample.

| Property | Value |
|---|---|
| Category | Sources |
| Reference class | `Wind` — `src/pysynthrack/modules/wind.py` |
| Reference renderer | `_render_wind` — `src/pysynthrack/audio/renderers/physical.py` |
| Polyphony | Voice-aware on `pitch_cv` / `gate`: one independent pipe per slot, as many as the larger slot count of the two; a mono one (or one with fewer slots, from its first slot) is shared by the pipes it lacks (engine §5.4). `breath_cv` is mono: a voice-buffer cable is summed over its slots, and the result is shared by every pipe |
| Channels | Mono |
| Latency | None (the pipe takes time to speak, set by `attack` and the breath) |
| External resources | None |

## What it does
A column of air kept singing by the player's breath for as long as `gate` is high. `model`
picks the mouth: `flute` — an air jet across the embouchure, breathy, hollow and nearly pure,
speaking in its overblown register; `reed` — a clarinet mouthpiece, hollow low down, reedy and
harmonic-rich when blown harder, reaching down to contrabass. `breath` is the blowing pressure,
`noise` the breath noise, `damping` the pipe's darkness.

## Inputs
| Port | Kind | Meaning, range & units | When unpatched |
|---|---|---|---|
| `pitch_cv` | cv | 1 V/oct, C4 = 0 V: f0 = 261.6256 · 2^cv Hz, clamped to 80…2500 Hz (`flute`) or 30…2500 Hz (`reed`). Read once per block: the value at the block's last rising gate edge if there is one, else the block mean. | C4 (261.63 Hz). |
| `gate` | gate | Breath on while high (above 0.5): the rising edge starts the `attack` ramp, the falling edge the `release` ramp. Per voice. | No breath: silence (a sounding pipe releases and dies away; with `pitch_cv` also unpatched the module resets to silence at once). |
| `breath_cv` | cv | Per sample: effective breath = `clamp(breath + cv_depth · cv, 0, 1)`. | Breath is `breath`. |

## Outputs
| Port | Kind | What it carries (range & units) |
|---|---|---|
| `out` | audio | The pipe, DC-free, × 2 × `level`. Peaks stay under 1.0 at the defaults for both models. Same voice layout as `pitch_cv` / `gate`. |

## Parameters
| Key | Type | Default | Range / options | Unit | What it does |
|---|---|---|---|---|---|
| `model` | enum | `"flute"` | `"flute"`, `"reed"` | — | The mouth: air jet or clarinet reed. Any other value acts as `"flute"`. Changing it restarts every voice (below). |
| `breath` | float | `0.5` | 0…1 | — | Blowing pressure, mapped per model from just-speaking (0) to hard-blown (1). The flute speaks across the whole range; the reed gets louder monotonically and nearly closes at 1. |
| `noise` | float | `0.15` | 0…1 | — | Breath noise: the breath pressure is multiplied by `1 + noise · w`, w uniform white noise in ±1. |
| `attack` | float | `0.04` | 0.001…10 | s | Linear breath ramp in after the gate rises. |
| `release` | float | `0.1` | 0.001…10 | s | Linear breath ramp out after the gate falls; then the pipe dies away on its losses. |
| `damping` | float | `0.5` | 0…1 | — | Pipe losses: higher = darker. |
| `cv_depth` | float | `1.0` | UI 0…4; engine clamps −10…10 | breath units per CV unit | Scales `breath_cv`. |
| `level` | float | `0.5` | 0…1 | × (linear) | Output level (after a fixed ×2). |
| `seed` | int | `1` | UI 0…999999; engine any value ≥ 0 (negative → 0, a fractional value truncates, non-numeric → 1) | — | Breath-noise seed. Every value, 0 included, gives a fixed, repeatable noise stream. |

## Behaviour
- **Breath envelope:** counted in samples from the gate edges — rises linearly 0 → 1 over
  `attack`; on a fall, ramps from wherever it is to 0 over `release`. Re-blowing during the
  release resumes the attack from the current level.
- **Breath noise** is a fresh seeded stream per note, keyed on (`seed`, module, voice slot, note
  count): renders are deterministic and identical at any block size; nothing is drawn before the
  first note.
- **Pitch** changes take effect at block boundaries (glides / vibrato step at block rate).
  Tuning: `reed` within ±8 cents C2…C6; `flute` within ±10 cents C3…C6 at moderate breath — hard
  breath low in its range pulls it sharp, as on a real flute. Non-finite pitch reads as C4.
- **Model switch** resets every voice; a gate still held is treated as a new note and re-attacks
  from silence.
- **Voices** start only on a rising edge. After the breath stops, a pipe whose envelope is 0 and
  whose block peak has fallen below 1e-5 (before `level`) stops: exact zeros, state cleared.
- **Controls:** `breath_cv` acts per sample; knob edits apply from the next block.
- **NaN:** a NaN sample on `breath_cv` is not filtered out — it turns every sounding pipe's output
  into NaN permanently (±inf merely pins the breath at its rail).

## Node UI
Standard controls: `model` dropdown; 0…1 sliders; `attack` / `release` drag fields 0.001…10 s;
`cv_depth` drag 0…4 "lvl/unit"; `seed` integer drag 0…999999.

## Persistence
All parameters are saved. Pipe state, envelopes and noise streams are runtime-only.

## Reconstruction notes
- Reference: STK-style waveguides — `flute` = Cook's slide flute, `reed` = STK clarinet; breath
  maps to mouth pressure 0.85 → 1.40 (flute) or 0.58 → 1.00 (reed).
- Invariants pinned by tests: a held note sustains bounded (< 1.0) for both models; the pitch
  tolerances above; release ends in exact zeros; same seed = identical render, different seed or
  `noise` 0 = different; one slot of a voice-buffer input matches mono; block-size independent at
  constant pitch.
- Quirk: the reference re-initialises every pipe whenever the block length changes between calls
  (a held note restarts from silence). Latent, since the engine renders a fixed block size; a port
  should keep state across block-length changes (engine §6.1).
