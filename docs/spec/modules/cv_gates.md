# `cv_gates` — CV Gates
> Seventeen per-key enveloped CV outputs (C4…E5) from the computer keys, all sharing one ADSR setting.

| Property | Value |
|---|---|
| Category | Sources |
| Reference class | `CVGates` — `src/pysynthrack/modules/cv_gates.py` |
| Reference renderer | `_render_cv_gates` — `src/pysynthrack/audio/renderers/io.py` |
| Polyphony | Mono: 17 independent mono outputs, one envelope per key; not voice-aware |
| Channels | Mono (control outputs) |
| Latency | None; key events take effect at the next block boundary |
| External resources | The computer keyboard (key events from the app window) |

## What it does
An amplitude/trigger controller, the amplitude counterpart of `cv_keyboard`.
Each of the 17 note keys has its own CV jack that idles at 0 and, while the key
is held, runs its own ADSR (shared settings) toward 1. Fan one jack out to the
`amp_cv` of several oscillators or VCAs and one keystroke envelopes them all.
No pitch, no velocity.

## Inputs
None.

## Outputs
| Port | Kind | What it carries (range & units) |
|---|---|---|
| `c4` | cv | Envelope (0…1) of note-key offset 0 — the lowest note key, which plays C4. |
| `cs4` | cv | Same, key offset 1 (C#4). |
| `d4` | cv | Same, key offset 2 (D4). |
| `ds4` | cv | Same, key offset 3 (D#4). |
| `e4` | cv | Same, key offset 4 (E4). |
| `f4` | cv | Same, key offset 5 (F4). |
| `fs4` | cv | Same, key offset 6 (F#4). |
| `g4` | cv | Same, key offset 7 (G4). |
| `gs4` | cv | Same, key offset 8 (G#4). |
| `a4` | cv | Same, key offset 9 (A4). |
| `as4` | cv | Same, key offset 10 (A#4). |
| `b4` | cv | Same, key offset 11 (B4). |
| `c5` | cv | Same, key offset 12 (C5). |
| `cs5` | cv | Same, key offset 13 (C#5). |
| `d5` | cv | Same, key offset 14 (D5). |
| `ds5` | cv | Same, key offset 15 (D#5). |
| `e5` | cv | Same, key offset 16 (E5) — the highest note key, `;` (dead in the reference; see Reconstruction notes). |

## Parameters
| Key | Type | Default | Range / options | Unit | What it does |
|---|---|---|---|---|---|
| `attack` | float | `0.01` | UI 0…5; engine floors at 0, no upper clamp | s | Linear rise time for a full 0 → 1 (from a non-zero level the rise is proportionally shorter). Below one sample it reaches 1 on the first sample. |
| `decay` | float | `0.1` | UI 0…5; engine floors at 0 | s | Linear fall from 1 to `sustain`. |
| `sustain` | float | `0.8` | UI 0…1; engine clamps 0…1 | level | Held level while the key stays down; 1 = no decay dip. |
| `release` | float | `0.3` | UI 0…5; engine floors at 0 | s | After key-up, linear fall from the current level to 0, always taking exactly this long. |

## Behaviour
- Fixed mapping on the 17-key note map (app-shell §3.2): no `octave`
  parameter — key offset *i* drives output *i* whatever octave other
  keyboards use; notes outside C4…E5 are ignored.
- Each key's envelope is independent (holding C does not disturb E).
- Key state is read once per block: an envelope starts or releases on the first
  sample of the next block; a tap that starts and ends between two block reads
  is lost.
- Re-press mid-release: the attack resumes from the current level (no snap to
  0). Release from mid-attack: falls from the level reached over the full
  `release` time.
- Parameters are read every block; a `sustain` change applies at once to keys
  that are sustaining.
- Panic (Stop audio, loading or clearing a patch) releases every key normally
  from its current level. Envelope state survives Stop/Start and recompiles.

## Node UI
`attack`, `decay`, `release` sliders 0…5 s (`%.3f s`); `sustain` slider 0…1.
Each output shows the standard CV meter.

## Persistence
The four parameters are saved. Held-key flags and envelope levels are
runtime-only.

## Reconstruction notes
- Each key runs the standalone `adsr` state machine (idle → attack → decay →
  sustain → release → idle) under a block-constant gate.
- Invariants pinned by tests: idle outputs are exact zeros; attack reaches
  exactly 1.0; settles to `sustain` (±1e-4); `sustain` 1 holds exactly 1;
  release ends at exactly 0.0; `attack` 0 gives 1.0 on the first sample; keys
  independent; re-press mid-release starts above 0.
- Reference quirk: the top note key `;` is dead (the toolkit names it `Colon`;
  the map asks for `Semicolon`), so `e5` can never fire from the keyboard. A
  port should implement all 17 keys (app-shell §3.2).
