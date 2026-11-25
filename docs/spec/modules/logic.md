# `logic` — Logic
> Two-input gate algebra with all outputs live at once: AND, OR, XOR, NAND and NOT A.

| Property | Value |
|---|---|
| Category | Modulation |
| Reference class | `Logic` — `src/pysynthrack/modules/logic.py` |
| Reference renderer | `_render_logic` — `src/pysynthrack/audio/renderers/cv_routing.py` |
| Polyphony | Mono. A voice-buffer gate input is summed over its rows (the house collapse), so it reads high while any voice is high. The outputs are mono |
| Channels | Mono |
| Latency | None |
| External resources | None |

## What it does
Boolean glue for rhythm patches. Cross a clock with a `euclidean` pattern:
`and` is the pattern gated to the clock's width; `xor` is the complementary
rhythm, hitting where the pattern rests; `not_a` inverts a gate. To turn a
CV into a gate, use `schmitt`.

## Inputs
| Port | Kind | Meaning, range & units | When unpatched |
|---|---|---|---|
| `a` | gate | Operand A; high when > 0.5. | Reads low. |
| `b` | gate | Operand B; high when > 0.5. | Reads low. |

## Outputs
| Port | Kind | What it carries (range & units) |
|---|---|---|
| `and` | gate | a ∧ b. |
| `or` | gate | a ∨ b. |
| `xor` | gate | a ⊕ b. |
| `nand` | gate | ¬(a ∧ b). High when nothing is patched. |
| `not_a` | gate | ¬a. High when `a` is unpatched. |

## Parameters
None.

## Behaviour
- Each input is thresholded per sample (> 0.5, so NaN reads low), and the
  outputs are exactly 0.0 or 1.0, whatever the input levels.
- No state. Outputs change on the same sample as their inputs.
- With nothing patched, `nand` and `not_a` idle high (the normalled-NAND
  trick) and the rest are low. With only `a` patched, `or` and `xor` pass a,
  and `and` stays low.

## Node UI
Jacks only; no controls.

## Persistence
Nothing beyond the module itself; no runtime state.

## Reconstruction notes
- Pinned by tests: full truth tables for every output. The 0.5 threshold
  decides, not the amplitude (0.4 is low, 0.7 is high), and outputs are
  clean 0/1. Idle states with `b` or both inputs unpatched. A 16-row voice
  gate collapses to any-voice-high. `xor` of a clock and a euclidean
  pattern is the complementary rhythm.
