# `fader_seq` — Fader Seq
> The `sequencer` engine behind a hardware-style panel: sixteen vertical pitch faders, each with an on/off tick.

| Property | Value |
|---|---|
| Category | Modulation |
| Reference class | `FaderSeq` — `src/pysynthrack/modules/fader_seq.py` |
| Reference renderer | `_render_sequencer` — `src/pysynthrack/audio/renderers/sequencing.py` |
| Polyphony | Mono, as `sequencer` (voice-slot sources summed; any voice high reads high) |
| Channels | Mono |
| Latency | None |
| External resources | None |

## What it does
Exactly the [`sequencer`](sequencer.md) — same engine, same ports, same
parameter keys and defaults — with a different front panel: a bank of
vertical faders whose heights *are* the tune (Korg SQ-10 lineage). It is a
separate module type only so a saved patch remembers which panel it uses.
**All behaviour is specified in `sequencer.md`;** this file documents the
panel and the one panel-imposed range.

## Inputs
| Port | Kind | Meaning, range & units | When unpatched |
|---|---|---|---|
| `clock` | gate | One step per rising edge — as `sequencer`. | Nothing advances; `cv` holds, `gate` 0. |
| `reset` | gate | Rewind to before the start — as `sequencer`. | Free-running loop. |
| `reverse` | gate | Per-edge direction flip, read on the clock-edge sample — as `sequencer`. | Never reversed. |

## Outputs
| Port | Kind | What it carries (range & units) |
|---|---|---|
| `cv` | cv | Current step's pitch, `semitones / 12` (1 V/oct, 0 = C4), held per step — as `sequencer`. |
| `gate` | gate | High while the clock is high and the current step is on — as `sequencer`. |

## Parameters
Identical keys, types, defaults and engine semantics to `sequencer`. The only
difference: the panel's faders write **integer** semitones in −12…+12.

| Key | Type | Default | Range / options | Unit | What it does |
|---|---|---|---|---|---|
| `steps` | int | `8` | 1…16 | steps | Loop length (as `sequencer`). |
| `direction` | enum | `"forward"` | `"forward"`, `"backward"`, `"pendulum"`, `"random"` | — | Visiting order (as `sequencer`). |
| `seed` | int | `1` | UI 0…999999; engine ≥ 0 | — | Random-direction stream (as `sequencer`). |
| `step1_pitch` | float | `0.0` | Fader −12…+12 whole st; engine unclamped (a patch file may hold any value) | st | Pitch of step 1. |
| `step1_on` | bool | `true` | — | — | `false` = rest (tick kept, gate 0). |
| `step2_pitch` | float | `2.0` | as step 1 | st | Pitch of step 2. |
| `step2_on` | bool | `true` | — | — | Step 2 on/rest. |
| `step3_pitch` | float | `4.0` | as step 1 | st | Pitch of step 3. |
| `step3_on` | bool | `true` | — | — | Step 3 on/rest. |
| `step4_pitch` | float | `5.0` | as step 1 | st | Pitch of step 4. |
| `step4_on` | bool | `true` | — | — | Step 4 on/rest. |
| `step5_pitch` | float | `7.0` | as step 1 | st | Pitch of step 5. |
| `step5_on` | bool | `true` | — | — | Step 5 on/rest. |
| `step6_pitch` | float | `9.0` | as step 1 | st | Pitch of step 6. |
| `step6_on` | bool | `true` | — | — | Step 6 on/rest. |
| `step7_pitch` | float | `11.0` | as step 1 | st | Pitch of step 7. |
| `step7_on` | bool | `true` | — | — | Step 7 on/rest. |
| `step8_pitch` | float | `12.0` | as step 1 | st | Pitch of step 8 (defaults 1–8 = C-major scale). |
| `step8_on` | bool | `true` | — | — | Step 8 on/rest. |
| `step9_pitch` | float | `0.0` | as step 1 | st | Pitch of step 9. |
| `step9_on` | bool | `true` | — | — | Step 9 on/rest. |
| `step10_pitch` | float | `0.0` | as step 1 | st | Pitch of step 10. |
| `step10_on` | bool | `true` | — | — | Step 10 on/rest. |
| `step11_pitch` | float | `0.0` | as step 1 | st | Pitch of step 11. |
| `step11_on` | bool | `true` | — | — | Step 11 on/rest. |
| `step12_pitch` | float | `0.0` | as step 1 | st | Pitch of step 12. |
| `step12_on` | bool | `true` | — | — | Step 12 on/rest. |
| `step13_pitch` | float | `0.0` | as step 1 | st | Pitch of step 13. |
| `step13_on` | bool | `true` | — | — | Step 13 on/rest. |
| `step14_pitch` | float | `0.0` | as step 1 | st | Pitch of step 14. |
| `step14_on` | bool | `true` | — | — | Step 14 on/rest. |
| `step15_pitch` | float | `0.0` | as step 1 | st | Pitch of step 15. |
| `step15_on` | bool | `true` | — | — | Step 15 on/rest. |
| `step16_pitch` | float | `0.0` | as step 1 | st | Pitch of step 16. |
| `step16_on` | bool | `true` | — | — | Step 16 on/rest. |

## Behaviour
- Identical to `sequencer` in every respect (next-step rule, directions,
  `reverse`, reset, rests, held `cv`, live edits): for the same parameters
  and inputs the outputs are bit-identical, reversed or not.
- Each `fader_seq` keeps its own runtime state, independent of any
  `sequencer` in the patch.
- The ±12 fader range limits only what the mouse writes; fractional or
  out-of-range pitches loaded from a patch file play exactly as stored.

## Node UI
A dedicated panel replaces the per-parameter rows:
- a `steps` slider (1…16); beside it a `direction` combo and a `seed` drag
  (0…999999);
- sixteen vertical integer faders side by side (−12…+12, no value text);
  under each, its step number and an on/off checkbox (`stepN_on`);
- hovering a fader shows its note, e.g. `+7 st (G4)` (0 = C4). A stored
  value that is fractional or outside ±12 is *shown* rounded and clamped to
  the fader, but not rewritten until that fader is moved; moving it stores
  the integer as a float.

## Persistence
As `sequencer`: all parameters saved; the module type `fader_seq` records
the panel choice. Step position, heading, random stream and held `cv` are
runtime-only.

## Reconstruction notes
- Implement as the `sequencer` engine plus a different panel; keep the two
  types' parameter and port lists identical.
- Pinned by tests: parameter and port contracts equal `sequencer`'s;
  bit-identical A/B renders (including `reverse` and `backward`); the
  default pitches fit within ±12.
