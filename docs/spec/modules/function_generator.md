# `function_generator` — Function Generator
> West-coast rise/fall function: envelope, LFO, clock or gate delay, with curve shaping, rate CVs and end-of-rise/end-of-cycle pulses.

| Property | Value |
|---|---|
| Category | Modulation |
| Reference class | `FunctionGenerator` — `src/pysynthrack/modules/function_generator.py` |
| Reference renderer | `_render_function_generator` — `src/pysynthrack/audio/renderers/mod_sources.py` |
| Polyphony | Voice-aware via `trig`. A voice-buffer trigger runs one independent function per row, and all four outputs get the same rows. A mono or unpatched trigger runs one function. `rate_cv` is always summed to mono. `rise_cv` / `fall_cv` are per row when they carry the same row count as a voice-buffer `trig`; otherwise they are summed to mono and shared |
| Channels | Mono |
| Latency | None |
| External resources | None |

## What it does
A ramp up over `rise` and down over `fall`. What it becomes depends on `mode` and
the cabling:
- a percussive (`trigger`) or sustaining (`gate`) envelope;
- a free-running `loop`: a lopsided triangle/saw LFO on `out`, or a clock on `eoc`;
- a gate delay: in `trigger` mode, `eoc` fires `rise + fall` after each trigger.

`eor` and `eoc` announce the top and the bottom. `out_inv` is the same function
upside down: into a VCA it ducks the signal on each trigger.

## Inputs
| Port | Kind | Meaning, range & units | When unpatched |
|---|---|---|---|
| `trig` | gate | Start, sustain or sync, depending on `mode` (Behaviour). | `trigger` and `gate` modes rest at 0 (a mono function already running finishes its shape — in `gate` mode it falls at once); `loop` free-runs. A voice-path function restarts at rest when the cable goes (layout change). |
| `rate_cv` | cv | Both slopes, 1 V/oct on the rate (+1 = twice as fast), block mean. A voice buffer is summed. **No depth knob.** | No change. |
| `rise_cv` | cv | Rise only, same law. It adds in octaves to `rate_cv`, and the total is clipped to ±5. Block mean; per row as in Polyphony. **No depth knob.** | No change. |
| `fall_cv` | cv | Fall only, same as `rise_cv`. | No change. |

Effective times: `rise_eff = rise / 2^clip(mean(rate_cv) + mean(rise_cv), ±5)`,
and likewise for `fall_eff`. A non-finite total reads as 0.

Stage lengths in samples:
- **R** = max(1, round(`rise_eff`·fs)) and **F** = max(1, round(`fall_eff`·fs)),
  rounding half to even.
- **P** (the end-pulse length) = max(1, min(round(0.002·fs), max(1, ⌊(R + F)/4⌋))).
  That is 88 samples at 44.1 kHz unless the cycle is shorter than about 8 ms.

## Outputs
| Port | Kind | What it carries (range & units) |
|---|---|---|
| `out` | cv | The function, 0…1. |
| `out_inv` | cv | Exactly 1 − `out` on every sample: 1 at rest and on a parked row, 0 at the top. |
| `eor` | gate | End of rise: high for P samples, starting on the sample the rise reaches 1. |
| `eoc` | gate | End of cycle: high for P samples, starting on the sample the fall reaches 0. |

## Parameters
| Key | Type | Default | Range / options | Unit | What it does |
|---|---|---|---|---|---|
| `mode` | enum | `"trigger"` | `"trigger"`, `"gate"`, `"loop"` | — | What `trig` means (Behaviour). Any other value acts as `"trigger"`. |
| `rise` | float | `0.05` | UI 0…10; engine clamps 0…10 (an unreadable value falls back to the default) | s | Rise time, 0 → 1. 0 gives a one-sample rise. |
| `fall` | float | `0.5` | UI 0…10; engine clamps 0…10 | s | Fall time, 1 → 0. 0 gives a one-sample fall. |
| `curve` | float | `0.0` | UI −1…+1 | — | Bends both slopes: 0 linear, + exponential, − logarithmic. |
| `curve_rise` | float | `0.0` | UI −1…+1 | — | Added to `curve` for the rise only; the sum is clamped to ±1. |
| `curve_fall` | float | `0.0` | UI −1…+1 | — | Added to `curve` for the fall only; the sum is clamped to ±1. |

**Curve law.**
- Per slope, c = clamp(`curve` + `curve_rise` (or `curve_fall`), −1, 1).
- The exponent is k = 1 + 3c for c ≥ 0, and 1/(1 − 3c) for c < 0, so k runs from
  1/4 to 4.
- Rise sample n (1…R) is (n/R)^k_rise. Fall sample n (1…F) is (1 − n/F)^k_fall.
- Positive c gives a slow-start rise and a fast-drop fall (percussive). Negative c
  gives a leaping rise and a lingering fall (swell).

## Behaviour
- **Modes:**

  | Mode | Rising edge on `trig` | `trig` falls | Rise completes | Fall completes |
  |---|---|---|---|---|
  | trigger | restart the rise from the current level | ignored | fall | idle at 0 |
  | gate | restart the rise from the current level | during rise or hold: fall from the current level | hold at 1.0 while `trig` is high | idle at 0 |
  | loop | sync: restart the rise from the current level | ignored | fall | rise again |

- **Click-free stage entry.** A rise entered at level L starts at the point where
  the rise curve equals L (round(R·L^(1/k_rise)) samples in) and plays the rest.
  A `gate`-mode release at level L starts where the fall curve equals L, so it
  lands early. Each entry uses the exponent of the stage being entered.
- **Exact timing** (integer sample counts).
  - From rest, the edge sample is the first rise sample.
  - The R-th rise sample is exactly 1.0 and starts `eor`; the F-th fall sample is
    exactly 0.0 and starts `eoc`.
  - A loop's period is exactly R + F samples and never drifts.
  - A new pulse while one is still high restarts its count.
- **Time changes mid-stage.** A change to the knob, or a CV's block mean, takes
  effect at the next block. The stage keeps its elapsed sample count against the
  new length, so `out` can **step** at that block start. A moving `rate_cv`
  therefore makes small block-rate steps.
- **Loop mode.** The mono path runs from its first block with nothing patched; a
  fresh start's first sample is one step into the rise. On the voice path a row
  that has never had its `trig` high stays parked at 0 (`out_inv` 1). Once
  triggered it cycles for good. This parking is deliberate (it saves CPU).
- **Self-patching.** `eoc → trig` works through a one-block late cable (§4.3), and
  the period becomes the cycle plus one block. `eor` into its own `trig` latches
  near the top instead of cycling.
- Gate edges follow the engine rule (§3.2).
- **Voice path:** rows are independent, and each is bit-identical to the mono path
  with the same trigger and CV values. Changing the row count, or switching
  between mono and voice, puts every function back at rest.

## Node UI
Standard controls:
- a `mode` dropdown;
- `rise` / `fall` drags (0…10, `%.3f s`);
- a `curve` slider (±1, `%.2f log/exp`);
- `curve_rise` / `curve_fall` sliders labelled "(+ curve)".

## Persistence
All parameters are saved. Stage, sample counter, level and pulse counters are
runtime-only.

## Reconstruction notes
- Invariants pinned by tests:
  - stages are exactly round(t·fs) samples (eor at sample R−1 and eoc at R+F−1
    after an edge at 0);
  - the loop period is constant over 40 blocks;
  - gate length is ignored in `trigger` mode;
  - `out_inv` is bit-exactly 1 − `out`;
  - a voice row equals the mono render;
  - unpatched rate CVs give arithmetic identical to `rate_cv` alone;
  - the per-slope total is clamped at 5 octaves.
- Rate CVs here have no depth parameter, an exception to §3.4's house rule
  (flagged).
