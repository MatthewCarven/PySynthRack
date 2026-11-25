# `cv_recorder` — CV Recorder
> Fixed-length CV looper: record a CV or knob gesture (replace/overdub) and loop it, with play/stop, reverse, speeds, one-shot and clock sync.

| Property | Value |
|---|---|
| Category | CV & Utilities |
| Reference class | `CVRecorder` — `src/pysynthrack/modules/cv_recorder.py` |
| Reference renderer | `_render_cv_recorder` — `src/pysynthrack/audio/renderers/sequencing.py` |
| Polyphony | Mono. `in` and the gate inputs are summed across voice slots (gates: any voice high reads high); `speed_cv` is averaged over all voice slots (idle ones included) and the block |
| Channels | Mono |
| Latency | None — while recording, `out` is the value just written |
| External resources | None (the loop lives in memory only) |

## What it does
The modulation looper. Records a control signal — a cable, or a hand on the
module's own `value` knob — into a loop of fixed length, then plays it back
for ever: a performed filter sweep becomes the filter's motion, an LFO
caught mid-bar becomes a repeating pattern. The head has a transport (stop,
reverse, three speeds plus a rate jack, one-shot laps) and can lock to a
clock in ticks.

## Inputs
| Port | Kind | Meaning, range & units | When unpatched |
|---|---|---|---|
| `in` | cv | The signal to record (any value; not clamped). | The `value` knob is the input, ramped linearly across each block from the previous block's value. |
| `clock` | gate | Tempo lock: `length` counts ticks (rising edges), `rec` changes wait for the next tick, and the head hard-syncs to position 0 every round(`length`)-th tick after the loop's creation. | `length` is seconds; `rec` acts on its own sample. |
| `rec` | gate | Level: record while high. The first honoured rise creates the loop, head at position 0 there. | Nothing is recorded; no loop exists until a first rise. (Reference quirk: pulling the cable mid-take does not end the take — recording continues until `clear` or a new cable falls.) |
| `clear` | gate | Rising edge: delete the loop, stop recording, drop any pending clocked `rec` change. `out` and `pos` read 0 until a new loop is created (a held `rec` must fall and rise again). | — |
| `play` | gate | `play_mode` `gate`: the head runs while high, stops while low. `one_shot`: each rising edge fires one lap; the level is ignored. | `gate`: always playing. `one_shot`: no lap ever fires (reference quirk: pulling a cable that was low fires one lap). |
| `reverse` | gate | Level, OR'd with the `reverse` parameter: the head runs backwards. | The parameter alone. |
| `speed_cv` | cv | Multiplies the playback rate, quantised: rate = clamp(floor(base · 2^clamp(`speed_cv_depth` · mean(cv), −4, 4) + 0.5), 1, 8) half-slots per sample, base = 1 / 2 / 4 for `0.5x` / `1x` / `2x` — i.e. 0.5x…4x in 0.25x steps, never 0. Block mean; non-finite reads as 0. | Rate is the `speed` setting. |

## Outputs
| Port | Kind | What it carries (range & units) |
|---|---|---|
| `out` | cv | The loop at the head; at a half-slot position the mean of the two neighbouring slots (wrapping). While recording, the value just written. 0 while no loop exists. |
| `pos` | cv | Head position ÷ loop length, 0 ≤ pos < 1 (a rising ramp, one cycle per loop at forward 1x); holds while stopped; 0 while no loop exists. |

## Parameters
| Key | Type | Default | Range / options | Unit | What it does |
|---|---|---|---|---|---|
| `length` | float | `4.0` | 0.05…60 (UI and engine clamp) | s, or clock ticks while `clock` is patched | Loop length, fixed when the loop is created. |
| `mode` | enum | `"overdub"` | `"replace"`, `"overdub"` | — | Recording writes the input (`replace`, a punch-in) or `feedback` × old + input (`overdub`). Other values act as `"overdub"`. |
| `feedback` | float | `1.0` | 0…1 (engine clamps) | × (linear) | Overdub: scaling of the existing layer (1 piles layers up; 0.5 halves the old layer every pass). |
| `value` | float | `0.0` | −1…1 (engine clamps) | CV units | The gesture knob — the input while `in` is unpatched. |
| `reverse` | bool | `false` | — | — | Head runs backwards (OR the `reverse` gate). |
| `speed` | enum | `"1x"` | `"0.5x"`, `"1x"`, `"2x"` | — | Playback head rate; recording always runs at 1x. Other values act as `"1x"`. |
| `speed_cv_depth` | float | `1.0` | −4…4 (UI and engine clamp) | rate doublings per CV unit | Scales `speed_cv` before quantisation. 0 disables the input. |
| `play_mode` | enum | `"gate"` | `"gate"`, `"one_shot"` | — | What the `play` jack means (see Behaviour). Other values act as `"gate"`. |

## Behaviour
- **Creation and size.** Unclocked: at the first `rec` rise,
  L = round(`length` · fs) samples (≥ 1). Clocked: at the first tick after a
  `rec` rise, but not before the clock's period is known (its second tick
  ever); L = round(`length` × period), period = samples between the last two
  ticks. The loop then runs for ever until `clear`. Later `length` or tempo
  changes don't resize it — a tempo change crops or wraps it between syncs.
- **Recording** happens only while the head moves: each sample writes the
  slot under the head (`replace`: input; `overdub`: `feedback` × old +
  input) and `out` is the new value. The record head always advances one
  slot per sample (1x) in the current direction whatever the speed; a
  record start snaps a half-slot head down to its slot. A take made in
  reverse plays as performed while reverse stays on, time-reversed after.
- **Clocked `rec`:** rises and falls both take effect on the next tick;
  only the latest pending change counts (a tap that rises and falls between
  two ticks does nothing).
- **Playback head:** moves `rate` half-slots per sample (`speed` ×
  `speed_cv`); forward wraps from the end to slot 0, reverse from slot 0 to
  the last slot. Rate, speed and direction changes never move the head; a
  flip turns round in place.
- **Clocked sync:** every round(`length`)-th tick after the creation tick
  (at least every tick) snaps the head to position 0 — in either direction,
  while stopped, and mid one-shot lap (its remaining travel unchanged).
- **`play`, `gate` mode:** low = stopped: `out` holds the slot under the
  head, `pos` holds, nothing is written; the rise resumes from that slot. A
  `rec` rise while stopped still creates and arms the loop; the take starts
  when `play` rises.
- **`play`, `one_shot` mode:** each rise (if a loop exists) puts the head on
  slot 0 (the last slot when reversed) and runs exactly one loop of travel
  — L slots, so half the time at 2x — then stops on the last slot played and
  holds it (a recorded ramp holds at its top). A rise mid-lap restarts the
  lap. Recording also moves the head (1x, from where it is); it stops again
  when `rec` falls.
- **Same-sample order:** clear, rec, tick, reverse, play — each takes effect
  from its own sample.
- **Knob input:** over a block of F samples, input[n] = prev +
  (`value` − prev) · (n + 1) / F, reaching the new value on the block's last
  sample — block-rate by nature. With `in` patched everything is block-size
  independent.
- `speed`, `speed_cv`, `mode` and `feedback` are read once per block.
  Transport Stop/Start keeps the loop.

## Node UI
Standard parameter controls (no readouts): `length` drag 0.05…60 labelled
`length (s | x clock)`, `mode` combo, `feedback` slider, `value` slider −1…1
labelled `value (the gesture knob)`, `reverse` checkbox labelled
`reverse (or gate)`, `speed` combo labelled `speed (play; rec is 1x)`,
`speed_cv_depth` drag −4…4 (`x2/unit`), `play_mode` combo labelled
`play_mode (the play jack)`.

## Persistence
All parameters are saved. The recorded loop itself is **not** saved: buffer,
head, pending clocked change, measured period, tick count and one-shot travel
are runtime-only — a reloaded patch starts with no loop (except for the
reference's engine-wide state inheritance on patch load, engine §6.4).

## Reconstruction notes
- The reference holds the head as an integer count of half-slots, which
  makes every rate block-size exact. L and the sync tick count round
  half-to-even.
- Quirk: clocked with a fractional `length`, the loop (round(`length` ×
  period) samples) and the sync interval (round(`length`) ticks, at least 1)
  disagree — e.g. 2.5 never plays the last half tick, 3.5 wraps and then
  restarts shortly after. Integer `length` is the musical case.
- Pinned by tests (fs 1000, `length` 0.1 → L 100): later passes replay the
  take bit-exact; the loop starts at the `rec` edge; `replace` changes only
  the punched stretch; overdub of 0.5 then 0.25 gives 0.75 (`feedback` 1) or
  0.5 (`feedback` 0.5); clocked `length` 4 at a 40-sample period → L 160, a
  press at 85 starts at tick 120; at `1x`, `speed_cv` −1/0/+1/≥2 → 0.5x/1x/
  2x/4x, with the 2↔3 half-slot boundary at rate 2.5; non-finite
  `speed_cv` = unpatched; one-shot holds the lap's end; block sizes 50 and
  250 render identically.
