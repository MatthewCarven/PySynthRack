# `midi_input` — MIDI Input
> A hardware MIDI controller as a 16-voice note source: built-in tone, per-voice gate and velocity, wheel/pressure CVs.

| Property | Value |
|---|---|
| Category | Sources |
| Reference class | `MIDIInput` — `src/pysynthrack/modules/midiinput.py` |
| Reference renderer | `_render_midi_input` — `src/pysynthrack/audio/renderers/io.py` |
| Polyphony | Voice-aware source: `out`, `gate`, `pitch_cv`, `velocity_cv` are 16 voice slots; `mod_cv` and `pressure_cv` are mono |
| Channels | Mono (per voice) |
| Latency | None added; MIDI events take effect at the next block boundary |
| External resources | A MIDI input port (optional MIDI library); the port is open only while audio runs |

## What it does
Plays a connected MIDI keyboard. Each note gets a built-in voice (the
`keyboard` voice plus velocity), and the module also exposes per-voice gates
and velocities for building voices in the patch, plus the pitch wheel, mod
wheel (CC 1) and channel aftertouch as CVs. Handles the sustain pedal (CC 64),
All Notes Off (CC 123) and running-status note-offs.

## Inputs
None.

## Outputs
| Port | Kind | What it carries (range & units) |
|---|---|---|
| `out` | audio | 16 voice slots: each sounding voice = `waveform` at its note's pitch (bent) × attack/release ramp × velocity (if `velocity_sensitive`) × `amp`; unused slots silent. |
| `gate` | gate | 16 voice slots: 1 while that voice's note is held or sustained by the pedal, else 0. |
| `pitch_cv` | cv | Pitch-wheel offset, 1 V/oct: `bend · bend_range / 12` (bend in −1…+0.99988). Not the note pitch. The same value in all 16 slots (idle ones included), block-constant. |
| `mod_cv` | cv | Mono: mod wheel (CC 1 value/127, 0…1) × `mod_scale`, block-constant. |
| `pressure_cv` | cv | Mono: channel aftertouch (value/127, 0…1) × `pressure_scale`, block-constant. |
| `velocity_cv` | cv | 16 voice slots: the voice's note-on velocity (0…1, after calibration), held while the slot is occupied (held, sustained or releasing) until reused; 0 for empty slots. Independent of `velocity_sensitive`. |

## Parameters
| Key | Type | Default | Range / options | Unit | What it does |
|---|---|---|---|---|---|
| `device` | string | `""` | `""` or a MIDI input port name | — | `""` = the first available port when the port opens. A named port that is absent gives no input (silent, logged). |
| `channel` | int | `0` | UI 0…16 | — | 0 = omni; 1…16 = only messages on that channel (every message type). Other values accept nothing. |
| `octave_shift` | int | `0` | UI −4…4 | octaves | Transpose on note arrival: note + 12·shift. Shifted notes outside 0…127 are dropped. |
| `velocity_sensitive` | bool | `true` | — | — | true: built-in tone level is linear in velocity; false: the tone plays at velocity 1. |
| `velocity_curve` | map | `{}` | `{"<raw note 0…127>": multiplier}`, string keys; dialog edits 0…4 | × | Per-key calibration: velocity = clamp(vel/127 · m, 0, 1), `m` looked up by the incoming (pre-shift) note; missing keys use 1.0. Affects tone and `velocity_cv`. |
| `waveform` | enum | `"sine"` | Same list as `keyboard` / `oscillator` | — | Built-in voice shape; an unrecognised name makes voices silent (gates/CVs still work). |
| `amp` | float | `0.5` | UI 0…1; no engine clamp | × (linear) | Level applied to every voice. |
| `bend_range` | float | `2.0` | UI 0…24; no engine clamp (negative inverts) | st | Full wheel deflection = ±`bend_range` semitones, on `pitch_cv` and the built-in voices. |
| `mod_scale` | float | `1.0` | UI 0…4; no engine clamp | × | Multiplier on the mod wheel for `mod_cv`. |
| `pressure_scale` | float | `1.0` | UI 0…4; no engine clamp | × | Multiplier on aftertouch for `pressure_cv`. |

Legacy keys accepted on load (written back under the new name): `volume` → `amp`.

## Behaviour
- Messages (after the channel filter):

  | Message | Effect |
  |---|---|
  | Note on, velocity > 0 | Allocate a voice at the calibrated velocity. |
  | Note on velocity 0, or note off | Release the voice (held as *sustained* while the pedal is down). |
  | Pitch wheel | bend = value / 8192, clamped to ±1. |
  | CC 1 | mod = value / 127 (7-bit only; CC 33 ignored). |
  | CC 64 | value ≥ 64 = pedal down, < 64 = up; pedal-up releases every sustained voice at once. |
  | Channel aftertouch | pressure = value / 127. |
  | CC 123 | Every voice cleared instantly (no release tail); wheel, mod, pressure and pedal untouched. |
  | Anything else (poly aftertouch, program change, other CCs incl. 120/121, clock, SysEx) | Ignored. |
- Voice allocation as engine §5.2 (lowest never-used slot; steal the oldest
  released, then oldest sustained, then oldest held). A note-on for a note
  still held updates its velocity without retriggering; re-striking a note that
  is sustained or releasing takes a new voice, and both sound.
- Built-in voice: `f = 440 · 2^((note − 69)/12) · 2^(bend·bend_range/12)`,
  phase continuous across bend moves; same fixed 5 ms / 20 ms linear ramp as
  `keyboard`; sustained voices stay at full level.
- MIDI state is read once per block: events land at the next block boundary,
  bend/mod/pressure step per block, and a note whose on and off both arrive
  between two block reads is neither heard nor gated.
- Port lifecycle: opened when the patch compiles (Start audio, and live
  recompiles after cable/node edits) — a changed `device` takes effect then;
  closed on Stop audio, which also clears every voice, returns wheel, mod and
  pressure to 0, lifts the pedal and cancels any calibration learn. Reference
  quirk: with `device` `""` every compile closes and reopens the port, so a
  live cable edit has that same reset effect; a named device is left open.
- Changing `octave_shift` while notes are held strands them: the note-off is
  shifted with the new value and finds no voice.
- Without the optional MIDI library the node still loads and renders silence
  (zeros on every output), logging what to install.

## Node UI
- `device` dropdown of MIDI input ports (listed when the node is built; always
  contains `""` and the saved name) with a **Refresh** button that
  re-enumerates in place (status `Refreshed MIDI devices: N found`).
- `channel` and `octave_shift` integer sliders; `velocity_sensitive` checkbox;
  `waveform` dropdown; `amp` slider; `bend_range` drag (`st`); `mod_scale`,
  `pressure_scale` drags (`x`). CV outputs show the standard CV meter.
- `velocity_curve`: a **Calibrate keys...** button with an `N keys calibrated`
  label. It opens a non-modal dialog with **Learn**/**Stop**, **Compute**,
  **Clear all**, a status line (`learning: N keys / M hits`) and one row per
  calibrated key (`C4 (60)`, a multiplier drag 0…4 `%.3f x`, an `x` remove
  button). Learn records raw (pre-curve, pre-shift) velocities while notes keep
  sounding (only while audio runs). Compute: each key's hits are averaged,
  target = mean of the per-key means, multiplier = target / key mean (rounded to
  4 decimals), merged into the existing map (other keys kept). Closing the
  dialog, or opening it for another node, ends learning.

## Persistence
All parameters are saved (`velocity_curve` as a string-keyed map; `device` by
name — an absent device keeps showing in the dropdown). Voices, wheel/mod/
pressure/pedal state and learn captures are runtime-only.

## Reconstruction notes
- The built-in voice is the `keyboard` voice (oscillator waveshapers + fixed
  attack/release ramp) with a velocity gain.
- Invariants pinned by tests: velocity clamped to 1; note-off resolves through
  the same octave shift; out-of-range shifted notes dropped; `pitch_cv` =
  bend·range/12 and it bends the tone; mod and pressure CVs = value·scale and
  never touch the tone; velocity scales amplitude unless `velocity_sensitive`
  is false; CC 64 at 64/127 = down, 63/0 = up; channel 3 accepts only wire
  channel index 2; curve keyed by raw note, clamped, string keys; capture is
  pre-curve; Compute: one key → 1.0, two keys normalised to their mean; a note
  starts at phase 0; voices are block-size exact.
