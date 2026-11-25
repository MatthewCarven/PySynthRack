# `keyboard` — Keyboard
> Computer keys play a built-in 16-voice tone; outputs per-voice audio and per-voice gates.

| Property | Value |
|---|---|
| Category | Sources |
| Reference class | `Keyboard` — `src/pysynthrack/modules/keyboard.py` |
| Reference renderer | `_render_keyboard` — `src/pysynthrack/audio/renderers/io.py` |
| Polyphony | Voice-aware source: `out` and `gate` are always 16 voice slots, one note per slot; a mono consumer receives the slot sum |
| Channels | Mono (per voice) |
| Latency | None; key events take effect at the next block boundary |
| External resources | The computer keyboard (key events from the app window) |

## What it does
A self-contained playable instrument. The note keys of the computer keyboard
(the 17-key note map, `A` … `;`, app-shell §3.2) play notes polyphonically through a simple
built-in oscillator voice with a fixed, click-free 5 ms attack / 20 ms release.
Each note sits in its own voice slot, so voice-aware modules downstream (ADSR,
VCA, filter) treat notes independently. No velocity, pitch bend, sustain pedal
or mod CV — those are on `midi_input`; for CV/gate only, use `cv_keyboard`.

## Inputs
None.

## Outputs
| Port | Kind | What it carries (range & units) |
|---|---|---|
| `out` | audio | 16 voice slots. A sounding slot carries `waveform` at its note's pitch × its attack/release ramp × `amp` (≈ ±`amp`); unused slots are silent. Notes add when summed, so N notes can peak near N·`amp`. |
| `gate` | gate | 16 voice slots. A slot is 1 while its key is physically held, 0 otherwise (block-constant). |

## Parameters
| Key | Type | Default | Range / options | Unit | What it does |
|---|---|---|---|---|---|
| `octave` | int | `4` | UI 0…8 | octaves | Octave of the note map: the lowest note key plays C of this octave; note = 12·(`octave`+1) + key offset (0…16). Default spans C4 (MIDI 60) … E5 (76). Applied when a key event arrives. |
| `waveform` | enum | `"sine"` | `"sine"`, `"saw"`, `"square"`, `"triangle"`, `"saw_blep"`, `"square_blep"`, `"triangle_blep"`, `"saw_wt"`, `"square_wt"`, `"triangle_wt"` | — | Voice shape; same shapes as `oscillator` (naive / PolyBLEP / wavetable), square fixed at 50%. An unrecognised name makes the voices silent (gates still work). |
| `amp` | float | `0.5` | UI 0…1; engine applies any value unclamped | × (linear) | Level of every voice. |

Legacy keys accepted on load (written back under the new name): `volume` → `amp`.

## Behaviour
- Pitch: 12-TET with A4 (MIDI 69) = 440 Hz, `f = 440 · 2^((note − 69)/12)`. A
  voice starts at phase 0 on its note-on.
- Per-voice amplitude ramp (not adjustable): linear rise from the current level
  at full scale per 5 ms, hold at 1 while gated, linear fall at full scale per
  20 ms after key-up (so a release from a lower level is shorter).
- Key events are read once per block: a press or release lands on the first
  sample of the next block and the gate is block-constant. A note pressed and
  released between two block reads produces no sound and no gate.
- Voice allocation (16 slots, engine §5.2): a new note takes the lowest-numbered
  slot never used since the last panic; when none is left it steals the oldest released
  voice, then (more than 16 keys down) the oldest held voice. Released voices
  keep their slot (silent once the tail ends) until stolen. A reassigned slot
  restarts phase and ramp from 0; if a note lands back in the slot still
  holding that same note, the voice continues (phase unbroken, ramp re-attacks
  from its current level).
- Every key-accepting module (`keyboard`, `cv_keyboard`, `cv_gates`) hears the
  same key presses, each mapping them with its own octave. OS auto-repeat is
  debounced: one note-on per physical press.
- Panic — Stop audio, loading or clearing a patch — empties every slot at once
  (no release tail).
- Changing `octave` while a key is held: the release is mapped with the new
  octave, so the held note never releases (stuck until stolen or panic).
- Note keys are delivered even while a text field has focus or Ctrl/Alt is held
  (unlike `key_trigger`).

## Node UI
Standard controls only: an integer slider for `octave` (0…8), a dropdown for
`waveform`, a slider for `amp` (0…1).

## Persistence
All parameters above are saved. Held notes and voice state are runtime-only.

## Reconstruction notes
- Voices reuse the oscillator's waveshapers; the ramp is 5 ms up / 20 ms down
  in whole samples (floor(0.005·sr), floor(0.020·sr)).
- Reference quirk: the top note key `;` is dead — the toolkit names that key
  `Colon` and the map asks for `Semicolon` — so only 16 keys sound and the top
  note (E5 at octave 4) cannot be played. A port should implement all 17 keys
  (app-shell §3.2).
- Invariants pinned by tests: no keys → every slot and gate exactly 0; first
  note in slot 0, second in slot 1 without disturbing slot 0's gate; a note's
  first sample is ≈ 0 (ramp); key `A` at octave 4 = MIDI 60, `H` = MIDI 69;
  voice phase and ramp are identical at any block size (events on block
  boundaries); the release tail decays to exact silence.
