# `lfo` — LFO
> Low-frequency CV oscillator (sine, triangle, square, saw, seeded stepped random) with a rate CV and a sample-accurate phase reset.

| Property | Value |
|---|---|
| Category | Modulation |
| Reference class | `LFO` — `src/pysynthrack/modules/lfo.py` |
| Reference renderer | `_render_lfo` — `src/pysynthrack/audio/renderers/mod_sources.py` |
| Polyphony | Voice-aware via `rate_cv` only. A voice buffer there gives each row its own phase, rate, random value and generator, and the output gets the same rows. Otherwise there is one phase and the output is mono |
| Channels | Mono |
| Latency | None (a reset lands on its own sample) |
| External resources | None |

## What it does
The everyday modulation source. Output is unipolar by default (0…`depth`), so it
goes straight into `vca.cv` for tremolo. Switch on `bipolar` for vibrato or a
filter wobble. A gate into `reset` makes a key-synced LFO that starts every note
at `phase`. The `random` shape is a stepped sample-and-hold, and a non-zero
`seed` makes its sequence repeat.

## Inputs
| Port | Kind | Meaning, range & units | When unpatched |
|---|---|---|---|
| `rate_cv` | cv | Exponential rate, read **once per block** as the block mean: `rate_eff = rate · 2^(cv_depth · mean)`. The exponent is clipped to ±64 and the result clamped to 0.001…0.45·fs Hz. A voice buffer makes the module voice-aware (each row uses its own row mean). | Rate is `rate` (clamped). |
| `reset` | gate | A rising edge restarts the phase at `phase` **on that sample**. Voice path: a voice buffer with the module's row count resets each row from its own row, a mono gate resets every row, and any other row count is summed and applied to every row. Mono path: a voice buffer is summed (any voice high counts). | Free-running. |

## Outputs
| Port | Kind | What it carries (range & units) |
|---|---|---|
| `cv` | cv | Unipolar: `depth · (w + 1) / 2`, range 0…`depth`. Bipolar: `depth · w`, range ±`depth`. Here w is the waveform value in −1…+1 (table below). Mono, or a voice buffer as in Polyphony. |

## Parameters
| Key | Type | Default | Range / options | Unit | What it does |
|---|---|---|---|---|---|
| `waveform` | enum | `"sine"` | `"sine"`, `"triangle"`, `"square"`, `"saw"`, `"random"` | — | Shape (table below). Any other value gives w = 0: a constant `0.5 · depth` when unipolar, 0 when bipolar. |
| `rate` | float | `4.0` | UI 0.01…120; the engine clamps the effective rate to 0.001…0.45·fs | Hz | Cycles per second. |
| `depth` | float | `1.0` | UI 0…1; engine clamps 0…1 | linear | Output amplitude. |
| `bipolar` | bool | `false` | `false`, `true` | — | `false`: 0…`depth`. `true`: −`depth`…+`depth`. |
| `cv_depth` | float | `1.0` | UI 0…4; engine unclamped (negative inverts) | octaves per CV unit | Scales `rate_cv`; 0 makes it inert. |
| `phase` | float | `0.0` | UI 0…1; the engine wraps any value mod 1 | cycles | Where a fresh LFO starts and where a reset jumps to. |
| `seed` | int | `0` | UI 0…999999; engine reads negatives as 0 | — | The `random` shape's generator. 0 = unseeded (a new sequence every run). N ≥ 1 = a private generator (the same sequence every run). |

| Waveform | w over one cycle (phase φ 0 → 1) |
|---|---|
| sine | sin(2πφ): 0 rising at φ = 0, +1 at 0.25 |
| triangle | 1 − 4·\|φ − 0.5\|: −1 at φ = 0, +1 at 0.5 |
| square | +1 for φ < 0.5, −1 from 0.5 |
| saw | 2φ − 1: rising ramp, drops at φ = 0 |
| random | A held value, uniform in [−1, 1), redrawn at every wrap (φ passing 1 → 0) and at every reset |

## Behaviour
- **Phase.** Advances by `rate_eff`/fs per sample. A rate change (knob or block
  mean) continues from the phase already reached, with no jump. At a steady rate
  the phase at each sample is exact (counted in whole samples since the last
  rate change or reset), so the output is identical at every block size. A
  moving `rate_cv` changes the rate only at block starts.
- **Start and reset.** A fresh LFO's first sample is at `phase`, and so is the
  sample of a reset edge. Gate edges follow the engine rules (§3.2), so a reset
  that is already high on the first block fires at sample 0.
- **Moving the `phase` knob** acts as a reset at the next block's first sample,
  on every row, so the slider is audible without a cable. On `random` it draws a
  new value but does **not** re-seed.
- **Random draws.** The first block rendered with `random` draws a value at its
  first sample. After that, values are drawn only at wraps and resets; a reset
  that coincides with a wrap draws once. A wrap that falls on a block's first
  sample draws like any other.
- **Seed.**
  - `0` draws from the engine-wide unseeded generator, so the sequence is not
    reproducible.
  - N ≥ 1 uses a private generator, consumed only at draws, so the sequence is
    the same run to run and at every block size.
  - An edge on the `reset` **input** re-seeds the generator, so the same phrase
    replays from every reset. A bar-rate reset gives the same random phrase every
    bar.
  - Changing the seed live starts a new sequence; the held value stays until the
    next draw.
  - Non-random shapes never draw.
- **Voice path.**
  - Every row starts at `phase` and runs at its own rate from its own block mean
    (a row whose CV is 0 runs at `rate`; an idle row runs at whatever its CV row
    holds).
  - Each row has its own held value and its own copy of the generator, all seeded
    alike. Rows reset together play the same phrase in lockstep; a row reset on
    its own restarts only its own phrase. With seed 0 the rows draw from the shared
    unseeded generator.
  - Changing the row count, or switching between mono and voice, re-initialises
    every phase at `phase` and rebuilds the generators.
- **Non-finite input:** a NaN/inf `rate_cv` block mean reads as 0 (no modulation).
- Other parameter edits take effect at the next block.

## Node UI
Standard controls only: a `waveform` dropdown, a `rate` drag (`%.2f Hz`), a
`depth` slider, a `bipolar` checkbox, a `cv_depth` drag (`oct/unit`), a `phase`
slider (`%.2f cyc`) and a `seed` integer drag.

## Persistence
All parameters are saved. Phase, held value and generator state are runtime-only.
A seeded `random` LFO replays the same sequence after a reload; seed 0 does not.

## Reconstruction notes
- Invariants pinned by tests:
  - an unpatched `reset` at `phase` 0 is the plain free-run;
  - a single voice row is bit-identical to the mono render;
  - a free-running sine is bit-exact at blocks of 64/128/512/1000 (0.05, 4, 97
    and 100 Hz);
  - a seeded random LFO is bit-exact at 64 vs 512 with resets mid-stream;
  - a random LFO whose period is a multiple of the block size still changes value.
- Reference draws come from a PCG64 generator seeded with `seed`; a port
  guarantees "deterministic per seed", not the reference's exact values.
