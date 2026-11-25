# `key_trigger` — Key Trigger
> Binds one computer key (via Learn) to a gate, a 5 ms trigger pulse, or a press-to-toggle latch.

| Property | Value |
|---|---|
| Category | Sources |
| Reference class | `KeyTrigger` — `src/pysynthrack/modules/key_trigger.py` |
| Reference renderer | `_render_key_trigger` — `src/pysynthrack/audio/renderers/io.py` |
| Polyphony | Mono |
| Channels | Mono (control output) |
| Latency | None; key events take effect at the next block boundary |
| External resources | The computer keyboard (raw key events, by key name) |

## What it does
One node, one key, one control signal. Bind any letter, digit, punctuation key
or space with **Learn**, then use `gate` for momentary control, `trigger` to
clock a sequencer / reset a clock / fire an envelope, or `latch` for
tap-on/tap-off (e.g. a resampler brake or a mute). Drop one node per key.

## Inputs
None.

## Outputs
| Port | Kind | What it carries (range & units) |
|---|---|---|
| `out` | gate | 0/1, shaped by `mode`; 0 while unbound. |

## Parameters
| Key | Type | Default | Range / options | Unit | What it does |
|---|---|---|---|---|---|
| `key` | string | `""` | `""` (unbound) or a saved key name (app-shell §3.4): `A`…`Z`, `0`…`9`, `Spacebar`, `Comma`, `Period`, `Slash`, `Quote`, `Open_Brace`, `Close_Brace`, `Backslash`, `Minus`, `Plus` (the `=` key), `Tilde` (the `` ` `` key) | — | The bound key, matched by exact, case-sensitive name. Set by Learn. The intended set also covers `;` (see Reconstruction notes). |
| `mode` | enum | `"gate"` | `"gate"`, `"trigger"`, `"latch"` | — | How a press shapes `out`. Any other value behaves as `"gate"`. |

## Behaviour
- **gate**: 1 while the bound key is held. The held state is sampled once per
  block (block-constant), so a tap that starts and ends between two block reads
  is missed in this mode.
- **trigger**: each press emits one pulse of `max(1, round(0.005·sr))` samples
  (240 at 48 kHz) starting at the first sample of the next block, continued
  across block boundaries (length independent of block size). Holding does not
  re-fire; a press during a pulse restarts it at full length; several presses in
  one block give one pulse.
- **latch**: each press toggles the level, which holds through key-up; an even
  number of presses within one block cancels out. The latched level is runtime
  state, not a parameter: it starts at 0 for a new node and survives panic,
  Stop/Start and recompiles.
- Press edges are counted between block reads, so trigger and latch catch taps
  shorter than a block.
- Routing (app-shell §3.3): presses are ignored while Ctrl or Alt is held or a
  text field has focus; releases are always delivered, so a gate cannot stick
  on. OS auto-repeat is debounced (one press per physical press). Reserved keys
  (Delete, Backspace, Escape, Tab, Enter, …) cannot be bound. Any number of
  `key_trigger` / `key_cv` nodes may share a key, and note-keyboard modules
  still respond to keys in their own map.
- Panic (Stop audio, loading or clearing a patch) drops the held state and any
  pending press; the latch level is left alone.

## Node UI
- `mode` dropdown.
- **Learn** button and a caption `Key: <name>` (or `Key: (click Learn)`).
  Clicking Learn arms the node (button reads `Press a key...`, status bar
  `Press a key to bind (Learn again to cancel)`); the next bindable key press —
  even with a modifier held or a text field focused — becomes `key` (status
  `Bound key: <name>`) and does not itself fire the output. Clicking Learn again
  cancels (`Learn cancelled`); clicking another node's Learn moves the arming
  there. Only one node is armed at a time.

## Persistence
`key` (a portable key name, not a key code) and `mode` are saved. Held state,
pending presses, pulse progress and the latch level are runtime-only.

## Reconstruction notes
- Key names are the reference GUI toolkit's key identifiers (app-shell §3.4);
  a port needs a name ↔ physical-key table.
- Reference quirks: `;` cannot be bound (the toolkit calls that key `Colon`,
  which is missing from the bindable list). The list also offers `Space`,
  `Semicolon`, `Apostrophe`, `Equal` and `Backtick`, names the toolkit never
  produces, so they are never saved and a file holding one matches no key. A
  port should accept every spelling on load and write the saved names above.
- Invariants pinned by tests: an unbound node ignores every key; only the bound
  key registers; rebinding changes what matches; gate high while held, low
  after; latch toggles and survives release; two presses in one block net no
  change; trigger pulses then returns low, identically at different block
  sizes; each fresh press re-fires; panic releases and clears pending edges.
