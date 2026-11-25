# `cv_keyboard` — CV Keyboard
> Computer keys as a 16-voice 1 V/oct pitch-and-gate controller, plus twelve per-pitch-class gate jacks.

| Property | Value |
|---|---|
| Category | Sources |
| Reference class | `CVKeyboard` — `src/pysynthrack/modules/cv_keyboard.py` |
| Reference renderer | `_render_cv_keyboard` — `src/pysynthrack/audio/renderers/io.py` |
| Polyphony | Voice-aware source: `pitch_cv` and `gate` are 16 voice slots (same allocation as `keyboard`); the twelve `key_*` gates are mono |
| Channels | Mono (control outputs) |
| Latency | None; key events take effect at the next block boundary |
| External resources | The computer keyboard (key events from the app window) |

## What it does
The controller sibling of `keyboard`: the same keys and 16-voice allocation,
but no sound. It emits a per-voice pitch CV and gate so the voice is built in
the patch (`pitch_cv` → oscillator `freq_cv`, oscillator → VCA, `gate` → ADSR →
VCA cv), and twelve pitch-class gates so different keys can fire different
modules (e.g. `key_c` → a kick, `key_e` → a snare).

## Inputs
None.

## Outputs
| Port | Kind | What it carries (range & units) |
|---|---|---|
| `pitch_cv` | cv | 16 voice slots, block-constant: an occupied slot carries `(note − 60)/12` — 1 V/oct with C4 (MIDI 60) = 0, +1 per octave, 1/12 per semitone. Held after key-up until the slot is reused; never-used slots read 0. |
| `gate` | gate | 16 voice slots: 1 while that slot's key is physically held. |
| `key_c` | gate | Mono: 1 while any held note is a C (any octave), else 0. |
| `key_cs` | gate | As `key_c`, for C#. |
| `key_d` | gate | As `key_c`, for D. |
| `key_ds` | gate | As `key_c`, for D#. |
| `key_e` | gate | As `key_c`, for E. |
| `key_f` | gate | As `key_c`, for F. |
| `key_fs` | gate | As `key_c`, for F#. |
| `key_g` | gate | As `key_c`, for G. |
| `key_gs` | gate | As `key_c`, for G#. |
| `key_a` | gate | As `key_c`, for A. |
| `key_as` | gate | As `key_c`, for A#. |
| `key_b` | gate | As `key_c`, for B. |

## Parameters
| Key | Type | Default | Range / options | Unit | What it does |
|---|---|---|---|---|---|
| `octave` | int | `4` | UI 0…8 | octaves | Same 17-key note map as `keyboard` (app-shell §3.2): the lowest note key plays C of this octave (default C4…E5, so that key outputs `pitch_cv` 0). Applied when a key event arrives. |

## Behaviour
- Voice allocation and stealing, auto-repeat debounce, once-per-block key reads
  (a tap between two block reads is lost) and the stuck-note-on-octave-change
  case are exactly as `keyboard`.
- No velocity, no pitch bend, no envelope, no glide: pitch steps at note-on.
- `key_*` gates follow held notes only (octave-folded): C4 and C5 both raise
  `key_c`; it stays high while any held note is a C.
- Idle slots sit at 0 V (= C4), so a per-voice oscillator drones on every slot;
  articulate through a gate-driven VCA to silence idle and released voices.
  To play in tune, set the oscillator's base frequency to C4 = 261.6256 Hz.
- Feed `pitch_cv` to voice-aware inputs; an input that sums voice slots would
  add the pitches together.
- Panic — Stop audio, loading or clearing a patch — empties every slot:
  `pitch_cv` returns to 0 and every gate drops.

## Node UI
Standard controls only (an integer slider for `octave`, 0…8).

## Persistence
`octave` is saved. Held notes and voice slots are runtime-only.

## Reconstruction notes
- Invariants pinned by tests: `pitch_cv` C4 → 0, C5 → +1, C3 → −1, G4 → 7/12,
  A4 → 9/12 in the note's slot; two held notes raise exactly their two slots'
  gates; C4 + C5 raise only `key_c` while each slot carries its own pitch;
  releasing C4 while C5 is held keeps C4's pitch, drops its gate, and `key_c`
  stays high; panic zeroes everything; `pitch_cv` → oscillator `freq_cv` (base
  261.6256 Hz) through a gated VCA plays C5 at ≈ 523 Hz.
- Reference quirk: as on `keyboard`, the top note key `;` is dead (only 16 keys
  sound; E5 at octave 4 is unreachable). A port should implement all 17 keys
  (app-shell §3.2).
