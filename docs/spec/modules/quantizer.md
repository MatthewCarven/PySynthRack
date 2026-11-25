# `quantizer` — Quantizer
> Snaps a 1 V/oct pitch CV to the nearest note of a scale, continuously with hysteresis or on gate edges, with a note-changed trigger.

| Property | Value |
|---|---|
| Category | CV & Utilities |
| Reference class | `Quantizer` — `src/pysynthrack/modules/quantizer.py` |
| Reference renderer | `_render_quantizer` — `src/pysynthrack/audio/renderers/sequencing.py` |
| Polyphony | Voice-aware on `in`: a voice buffer gives both outputs the same rows, each row with its own held note and pulse. Mono in gives mono outs. `gate` is summed over its rows (the house collapse) and applies to every row. A change of `in`'s row count re-primes every row, with no trigger |
| Channels | Mono |
| Latency | None |
| External resources | None |

## What it does
Turns wandering voltages (random, LFO, sequencer) into melody. Whatever
consumes `out` lands in tune on the house pitch bus (1 V/oct, C4 = 0 V).
Patch `changed` into an envelope and each new note articulates itself.

## Inputs
| Port | Kind | Meaning, range & units | When unpatched |
|---|---|---|---|
| `in` | cv | Pitch CV, 1 unit per octave, 0 = C4. | Both outputs are mono silence and all state is dropped. Re-patching re-primes, with no trigger. |
| `gate` | gate | Optional. While patched, the module quantizes only at rising edges (> 0.5; the previous sample carries across blocks; it starts low) and holds in between. | Continuous mode: every sample is quantized. |

## Outputs
| Port | Kind | What it carries (range & units) |
|---|---|---|
| `out` | cv | `(held note + transpose) / 12`: the held note in semitones from C4, plus `transpose`, as pitch CV. |
| `changed` | gate | A trigger each time the held note changes: high for `max(1, round(0.005 · fs))` samples (220 at 44.1 kHz, the 0.5 rounded to even). |

## Parameters
| Key | Type | Default | Range / options | Unit | What it does |
|---|---|---|---|---|---|
| `root` | enum | `"C"` | `"C"`, `"C#"`, `"D"`, `"D#"`, `"E"`, `"F"`, `"F#"`, `"G"`, `"G#"`, `"A"`, `"A#"`, `"B"` | — | Transposes the scale's pitch classes (custom set included). Unknown → `"C"`. |
| `scale` | enum | `"major"` | `"chromatic"`, `"major"`, `"minor"`, `"harmonic minor"`, `"pentatonic major"`, `"pentatonic minor"`, `"dorian"`, `"mixolydian"`, `"blues"`, `"whole tone"`, `"custom"` | — | Allowed intervals above the root (table below). Unknown → chromatic. |
| `hysteresis` | float | `10.0` | 0…50 (UI slider and engine clamp; non-numeric → 10) | cents | Continuous mode only: how much closer a new note must be before the held note gives way. |
| `transpose` | float | `0.0` | UI −24…24 (shown as whole st); engine unclamped; non-numeric → 0 | st | Added to the output **after** quantizing, so the result may leave the scale. |
| `custom_c` | bool | `true` | `true` / `false` | — | `custom` scale: interval 0 above the root (the root itself). |
| `custom_cs` | bool | `true` | `true` / `false` | — | Interval +1 st. |
| `custom_d` | bool | `true` | `true` / `false` | — | +2 st. |
| `custom_ds` | bool | `true` | `true` / `false` | — | +3 st. |
| `custom_e` | bool | `true` | `true` / `false` | — | +4 st. |
| `custom_f` | bool | `true` | `true` / `false` | — | +5 st. |
| `custom_fs` | bool | `true` | `true` / `false` | — | +6 st. |
| `custom_g` | bool | `true` | `true` / `false` | — | +7 st. |
| `custom_gs` | bool | `true` | `true` / `false` | — | +8 st. |
| `custom_a` | bool | `true` | `true` / `false` | — | +9 st. |
| `custom_as` | bool | `true` | `true` / `false` | — | +10 st. |
| `custom_b` | bool | `true` | `true` / `false` | — | +11 st. |

| Scale | Intervals above root (st) |
|---|---|
| chromatic | 0 1 2 3 4 5 6 7 8 9 10 11 |
| major | 0 2 4 5 7 9 11 |
| minor | 0 2 3 5 7 8 10 |
| harmonic minor | 0 2 3 5 7 8 11 |
| pentatonic major | 0 2 4 7 9 |
| pentatonic minor | 0 3 5 7 10 |
| dorian | 0 2 3 5 7 9 10 |
| mixolydian | 0 2 4 5 7 9 10 |
| blues | 0 3 5 6 7 10 |
| whole tone | 0 2 4 6 8 10 |
| custom | the ticked `custom_*` intervals; if none are ticked, chromatic |

## Behaviour
- **Note table:** the allowed notes are the integer semitones n from −60 to
  +60 relative to C4 (MIDI 0…120) with `n mod 12` in
  {(interval + root) mod 12}. Input beyond the table snaps to its ends.
- **Nearest:** x = 12 · `in` semitones goes to the closest table note; an
  exact tie goes to the lower note.
- **Continuous, `hysteresis` 0:** held note = nearest(x) on every sample:
  semitone rounding in `chromatic`. This is the neutral setting, and it is
  deliberately not a passthrough.
- **Continuous, `hysteresis` h > 0** (h in semitones = cents / 100): with
  c = nearest(x), the held note switches to c only when c ≠ held and
  `|x − held| − |x − c| > h`. A wobble on a boundary does not flutter; a
  decisive move does switch.
- **Gated:** at each rising edge, every row takes nearest(x) at that sample,
  with no hysteresis. A gate that stays high across blocks is not a new edge.
- **Priming:** on the first block, and after a re-prime, each row's held note
  = nearest(its first sample), and no `changed` fires. In gated mode, that
  primed note is output until the first edge.
- **`changed`:** goes high at the sample where the held note changes. A
  pulse that runs past the block end continues into the next block.
  Another change during a pulse restarts the count, so changes less than
  one pulse apart merge into one longer pulse with a single rising edge.
- Block-size exact in all modes; parameter edits apply at the next block.
- Non-finite input: NaN snaps to the top table note (hysteresis 0 or gated)
  or is ignored (hysteresis > 0); ±inf pins to a table end.

## Node UI
- `root` and `scale` dropdowns; `hysteresis` slider (`%.0f ct`);
  `transpose` drag (`%.0f st`).
- The twelve `custom_*` tickboxes are drawn as two rows of six, labelled
  C, C#, D … B, and are always visible. Those labels name intervals from
  the root (they read correctly only when `root` is C). Flagged. In the
  reference, the tickboxes do not respond normally to the mouse-wheel
  nudge (flagged).
- `out` shows the standard CV meter.

## Persistence
All parameters are saved. The held notes, pulse counters and last gate
sample are runtime-only.

## Reconstruction notes
- Pinned by tests: every scale stays in its pitch classes and `root` shifts
  them; chromatic with hysteresis 0 is semitone rounding. 10 ct holds
  through ±4 ct boundary wobble, 0 ct flutters, and a decisive move switches
  even at 50 ct. `changed` fires once per new note for exactly 5 samples at
  fs 1000, carries across blocks, and never fires on the first block.
- Pinned, gated mode: it samples only on rising edges, holds without edges,
  and a held-high gate does not retrigger across blocks.
- Pinned, scales and voices: custom tickboxes work, and none ticked gives
  chromatic; transpose applies after quantizing (C + 1 = C#). Voice rows are
  independent; one row equals mono; block-size exact; unpatched gives zeros
  and drops state.
