# `slew` — Slew
> Slew limiter / lag for CV: separate rise and fall times, linear or exponential, with rate CVs and clock-relative times.

| Property | Value |
|---|---|
| Category | CV & Utilities |
| Reference class | `Slew` — `src/pysynthrack/modules/slew.py` |
| Reference renderer | `_render_slew` — `src/pysynthrack/audio/renderers/mod_sources.py` |
| Polyphony | Voice-aware via `in`. A voice buffer gives one running value per row, and the output gets the same rows. `rise_cv` / `fall_cv` are per row when they carry the same row count as a voice-buffer `in`; otherwise they are summed to mono and shared. A voice-buffer `clock` is summed |
| Channels | Mono |
| Latency | None (inherent lag only) |
| External resources | None |

## What it does
The output chases the input over time instead of jumping. Uses:
- polyphonic portamento (`cv_keyboard.pitch_cv → slew →` an oscillator);
- smoothing a stepped sequence or a square LFO;
- turning a gate into an attack/release shape;
- with rise 0 and a slow fall, a peak follower.

With a clock patched, the times follow the tempo.

## Inputs
| Port | Kind | Meaning, range & units | When unpatched |
|---|---|---|---|
| `in` | cv | The CV to follow. Any range. | Output is 0. The running value is forgotten, so a re-patch starts exactly at the new signal. |
| `rise_cv` | cv | 1 V/oct on the rise **rate**: `rise_eff = rise_time / 2^clip(mean, ±5)`, so +1 halves the time. Block mean; a non-finite mean reads 0. Per row as in Polyphony. **No depth knob.** | `rise_time` unchanged. |
| `fall_cv` | cv | Same as `rise_cv`, for falling moves. | `fall_time` unchanged. |
| `clock` | gate | While patched, both times are **multiples of the clock period**: the gap between the last two rising edges. They stay in seconds until two edges have been seen. | Times in seconds; the period memory is cleared. |

## Outputs
| Port | Kind | What it carries (range & units) |
|---|---|---|
| `out` | cv | The slewed signal, same units and layout as `in`. |

## Parameters
| Key | Type | Default | Range / options | Unit | What it does |
|---|---|---|---|---|---|
| `shape` | enum | `"linear"` | `"linear"`, `"exponential"` | — | Glide character (Behaviour). Any other value acts as `"linear"`. |
| `rise_time` | float | `0.1` | UI 0…10; engine ≥ 0, no upper limit | s, or × clock period | Upward moves. Linear: seconds per 1.0 CV unit of change. Exponential: time to cover 99 % of a jump. 0 = instant. |
| `fall_time` | float | `0.1` | UI 0…10; engine ≥ 0, no upper limit | s, or × clock period | Same as `rise_time`, for downward moves. |

## Behaviour
- **Linear.** Each sample the output moves toward the input by at most 1/(t·fs),
  where t is the rise or fall time depending on direction, and it lands exactly
  on the target. A jump of d units takes |d|·t: bigger jumps take longer, like
  an analog slew.
- **Exponential.** A one-pole: y[n] = a·y[n−1] + (1 − a)·x[n], with
  a = exp(−ln 100 / (t·fs)). The rise coefficient applies while x[n] ≥ y[n−1],
  otherwise the fall coefficient. It never quite arrives; 99 % of a jump takes t.
  At the same setting both shapes take about the same time and differ only in
  curve.
- A time ≤ 0 makes that direction instant.
- **Priming.** The first output sample equals the first input sample, so there is
  no swoop up from 0. This happens on the first block, after a re-patch of `in`,
  and whenever the row count changes.
- **Clock.**
  - The period is updated once per block from every edge up to the block's end,
    and applies to the whole block.
  - The effective time is `time × period / 2^oct`, so clock and CVs combine.
  - Edges are counted on absolute sample positions, carried across blocks.
- **Timing.** Times change only at block starts. With constant CVs and a steady
  clock the output is identical at every block size.
- **Non-finite input** (behaviour differs by shape; flagged):
  - linear: a NaN/inf sample passes through on that sample, and the next sample
    snaps straight to the input with no slew;
  - exponential: the running value becomes non-finite for good, until `in` is
    unpatched or the row count changes.
- **Voice path:** rows are independent; a row fed a constant matches the mono
  render fed that constant.

## Node UI
Standard controls: a `shape` dropdown and `rise_time` / `fall_time` drags
labelled "(s | x clock)" (0…10, `%.3f`).

## Persistence
All parameters are saved. Running values and clock memory are runtime-only.

## Reconstruction notes
- Invariants pinned by tests:
  - a linear glide reaches the target in `rise_time` per unit, with equal steps;
  - an exponential glide reaches 99 % in the set time, without overshoot;
  - a zero time passes the input through;
  - mono equals a single voice row;
  - output is identical at two block sizes;
  - CV is clamped at 5 octaves;
  - the period is carried across block joins.
- Rate CVs here have no depth parameter, an exception to §3.4's house rule
  (flagged).
