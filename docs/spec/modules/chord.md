# `chord` — Chord
> Turns a mono pitch + gate into a four-voice chord on four voice slots: presets, custom intervals, strum, spread, inversion, re-trigger.

| Property | Value |
|---|---|
| Category | CV & Utilities |
| Reference class | `Chord` — `src/pysynthrack/modules/chord.py` |
| Reference renderer | `_render_chord` — `src/pysynthrack/audio/renderers/sequencing.py` |
| Polyphony | Mono in → **4-slot** poly out on `pitch_cv` and `gate` (always 4 slots, never 16); `changed` is mono. Voice-slot inputs are summed across slots (feed a mono line) |
| Channels | Mono per voice slot |
| Latency | None (strum offsets are deliberate onset delays) |
| External resources | None |

## What it does
The arpeggiator's mirror: one melody line in, a chord out — each slot is the
input pitch plus an interval, ready for voice-aware oscillators, envelopes
and VCAs as if four keys were held. Four rows summed into a mono sink are up
to 4× the level of one (0.25 per row is unity).

## Inputs
| Port | Kind | Meaning, range & units | When unpatched |
|---|---|---|---|
| `pitch_cv` | cv | Root pitch, 1 V/oct, read every sample. | Root = 0 V (C4). |
| `gate` | gate | Mono gate (above 0.5 = high) that every enabled row follows. | All gate rows 0; `changed` silent. |

## Outputs
| Port | Kind | What it carries (range & units) |
|---|---|---|
| `pitch_cv` | cv | 4 voice slots: slot k = root + interval_k / 12 every sample (glides follow; a disabled slot still carries its pitch). |
| `gate` | gate | 4 voice slots: enabled rows follow the input gate, onsets staggered by `strum`; disabled rows always 0. |
| `changed` | gate | Mono pulse of round(0.002 · fs) samples (≈ 2 ms, minimum 1) when the sounding chord changes under a held gate. |

## Parameters
| Key | Type | Default | Range / options | Unit | What it does |
|---|---|---|---|---|---|
| `preset` | enum | `"major"` | `"major"` 0/4/7/12, `"minor"` 0/3/7/12, `"7"` 0/4/7/10, `"m7"` 0/3/7/10, `"maj7"` 0/4/7/11, `"sus2"` 0/2/7/12, `"sus4"` 0/5/7/12, `"dim"` 0/3/6/9, `"aug"` 0/4/8/12, `"5"` 0/7/12/off, `"custom"` | st | Interval table for slots 1–4. `"custom"` (or any unknown value) uses the slot parameters below. |
| `interval_1` | float | `0.0` | −24…24 (UI and engine clamp; non-numeric → 0) | st | Slot 1 offset (`custom` only). |
| `interval_2` | float | `4.0` | −24…24 | st | Slot 2 offset (`custom` only). |
| `interval_3` | float | `7.0` | −24…24 | st | Slot 3 offset (`custom` only). |
| `interval_4` | float | `12.0` | −24…24 | st | Slot 4 offset (`custom` only). |
| `enable_1` | bool | `true` | — | — | Slot 1 sounds (`custom` only). |
| `enable_2` | bool | `true` | — | — | Slot 2 sounds (`custom` only). |
| `enable_3` | bool | `true` | — | — | Slot 3 sounds (`custom` only). |
| `enable_4` | bool | `true` | — | — | Slot 4 sounds (`custom` only). |
| `strum` | float | `0.0` | 0…200 (UI and engine clamp) | ms | Onset stagger between successive enabled rows. |
| `spread` | bool | `false` | — | — | Opens the voicing: adds +12 st to slot 2 and −12 st to slot 3 (major → −5/0/12/16 as a set). |
| `inversion` | int | `0` | 0…3 (engine clamps; non-numeric → 0) | — | n times, the lowest enabled note goes up an octave. |
| `retrig` | bool | `false` | — | — | On each `changed` trigger, drop every gate row for one sample and re-strum. |

## Behaviour
- **Interval set:** preset (or custom slots and enables) → `spread` offsets
  → `inversion`: repeat n times, raising the lowest enabled slot (ties: the
  lower slot number) by 12 st. Slots keep their identity — only pitches move
  (major, inversion 1 → 12/4/7/12; 2 → 12/16/7/12; 3 → 12/16/19/12).
- **Strum:** on an input rise at sample t, the i-th enabled slot (i = 0, 1,
  … in slot order) rises at t + i · round(`strum` · fs / 1000); carried
  across blocks. On the input's fall every row drops on that sample and
  onsets not yet fired are cancelled. At `strum` 0 the enabled rows equal
  the input gate sample for sample.
- **`changed` triggers** only on samples where the gate is high now and was
  high on the previous sample: the root moved by ≥ 1/24 CV unit (half a
  semitone) from the previous sample (sequencer steps count, glides don't),
  or the interval set (after preset/spread/inversion, enables included)
  differs from the previous block's — flagged on the block's first sample.
  A fresh press, a jump while the gate is low, and the very first block
  never trigger. A new trigger restarts the pulse; carried across blocks.
- **`retrig`:** at each `changed` trigger sample all rows go low for that
  one sample, then re-strum from the next sample as if freshly pressed.
- **Live slot toggles under a held gate:** disabling drops the row at the
  next block; enabling joins at once at `strum` 0 but waits for the next
  press at `strum` > 0.
- Parameters are read once per block. Block-size independent.

## Node UI
`preset` combo; a four-row slot bank, each row an enable tickbox
(`enable_n`) beside a semitone drag (`interval_n`, −24…24, `st`); `strum`
slider 0…200 (`ms`); `spread` checkbox; `inversion` slider 0…3; `retrig`
checkbox.

## Persistence
All parameters are saved. Strum schedule, previous gate/root/interval set and
the `changed` countdown are runtime-only.

## Reconstruction notes
- Pinned by tests (fs 1000): preset rows exact (root D → +2 each); `"5"` gates
  slots 1–3 only; custom with `enable_3` off keeps its pitch but never
  gates; `strum` 15 ms → onsets 20, 35, 50, 65, all falling together; a fall
  before a scheduled onset cancels it; root +2 st under a held gate →
  `changed` high for samples 30–31; `retrig` + 3 ms strum → rows low at 30,
  re-rising at 31, 34, 37, 40; `inversion` 9 acts as 3; with `inversion` 0
  and `retrig` off the pitch and gate rows are exactly the plain chord (no
  inversion, no re-strum).
