# `key_cv` — Key CV
> Binds one computer key to a CV that moves (optionally gliding) between two chosen values; chainable via `in`.

| Property | Value |
|---|---|
| Category | Sources |
| Reference class | `KeyCV` — `src/pysynthrack/modules/key_cv.py` |
| Reference renderer | `_render_key_cv` — `src/pysynthrack/audio/renderers/io.py` |
| Polyphony | Follows `in`: a voice-buffer `in` gives an `out` with the same slot count (one shared key ramp applied to every slot); otherwise mono. `gate` is always mono |
| Channels | Mono |
| Latency | None; key events take effect at the next block boundary |
| External resources | The computer keyboard (raw key events, by key name) |

## What it does
The CV sibling of `key_trigger`. Bind a key with **Learn**; `out` sits at
`idle` while the key is up and moves to `active` while it is down (or latched
on) — any two numbers, e.g. +1 = an octave up on a 1 V/oct input. `glide`
turns the jump into a drift. Chain keys `out` → `in` so transposition keys
stack (`add`) or the last held key takes over (`override`).

## Inputs
| Port | Kind | Meaning, range & units | When unpatched |
|---|---|---|---|
| `in` | cv | CV combined with this key per `chain` (typically another `key_cv`'s `out`, or an LFO). A voice-buffer CV keeps its slots. Always read as CV (`units` does not apply). Non-finite samples read as 0. | Treated as 0: `out` is just the key's value (`idle` up, `active` down) in both chain modes. |

## Outputs
| Port | Kind | What it carries (range & units) |
|---|---|---|
| `out` | cv | The key's value combined with `in` (formulas below), per sample. |
| `gate` | gate | Mono: 1 while the key is active (held in gate mode, latched on in latch mode), block-constant; rises at the press even while `out` is still gliding. |

## Parameters
| Key | Type | Default | Range / options | Unit | What it does |
|---|---|---|---|---|---|
| `key` | string | `""` | As `key_trigger` (`""` = unbound; saved names per app-shell §3.4) | — | Bound key name, set by Learn. Unbound: `out` sits at `idle` (plus `in`). |
| `mode` | enum | `"gate"` | `"gate"`, `"latch"` | — | gate: active while held; latch: each press toggles. Any other value behaves as `"gate"`. |
| `units` | enum | `"cv"` | `"cv"`, `"semitones"` | — | `semitones`: `idle` and `active` are divided by 12 exactly (7 = a fifth on 1 V/oct; decimals allowed). Any other value reads as `cv`. |
| `idle` | float | `0.0` | UI soft ±10 (cv) / ±120 (st); engine accepts any finite value, non-finite → `0.0` | CV units or st | Value with the key up; exact at rest. |
| `active` | float | `1.0` | As `idle`; non-finite → `1.0` | CV units or st | Value with the key down; exact once reached. |
| `glide` | float | `0.0` | UI 0…60; engine clamps 0…60, non-finite → 0 | s | Time for a full idle ↔ active move at a constant rate; 0 = instant. |
| `chain` | enum | `"add"` | `"add"`, `"override"` | — | How `in` combines. Any other value behaves as `"add"`. |

## Behaviour
- A position `x` (0 = idle, 1 = active) moves toward its target (1 while
  active) at a constant `1/(glide·sr)` per sample, starting with the first
  sample of the block after the key change; a full move takes exactly `glide`
  seconds, so letting go part-way returns in proportionally less time.
- `value = idle·(1 − x) + active·x` (exactly `idle` at x = 0, `active` at x = 1).
- `add`: `out = in + value` — keys stack.
  `override`: `out = (1 − x)·(in + idle) + x·active` — while held this key
  crossfades the chain to its own `active`; at rest it passes `in + idle`. The
  last held override key in a chain wins.
- Only the key-driven position glides; edits to `idle`, `active` or `units`
  apply at the next block (the output jumps).
- Key state is read once per block: in gate mode a tap between two block reads
  is missed; latch counts presses (an odd number in a block toggles).
- Routing, auto-repeat debounce, reserved keys and Learn: as `key_trigger`
  (app-shell §3.3).
  Panic drops a held key (gate mode returns toward `idle`) but keeps the latch
  and the glide position; both survive Stop/Start and recompiles.

## Node UI
Learn button and key caption (as `key_trigger`); `mode` dropdown; `units`
dropdown — switching converts `idle` and `active` (×12 into semitones, ÷12
back) so the output does not move (a hand edit of the patch file does not
convert); `idle` / `active` drags (cv: ±10, 3 decimals; semitones: ±120,
`%.2f st`, re-ranged on a units switch); `glide` drag 0…60 s labelled
`glide (0 = snap)`; `chain` dropdown. `out` shows the standard CV meter.

## Persistence
All seven parameters are saved. Held state, latch level and glide position are
runtime-only.

## Reconstruction notes
- Invariants pinned by tests: `idle` up / `active` down exactly; unbound sits at
  `idle`; latch toggles; a full glide takes `glide·sr` samples with the first
  sample at `active/n` (from idle 0); half-way release returns in half the time
  (±2 samples); the glide matches across block sizes within 1e-6; `add` stacks
  (+1, +7/12, −1); `override` takes over then gives back; an override glide
  starts at `in` and ends exactly at `active`; `idle` offsets `in` in both modes;
  a voice-buffer `in` keeps its slots; NaN on `in` reads 0; semitones are
  exactly value/12; a units switch keeps the output.
- Reference key-name quirks as `key_trigger` (`;` cannot be bound; `Space`,
  `Semicolon`, `Apostrophe`, `Equal`, `Backtick` are never produced).
