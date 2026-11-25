# `crossover` — Crossover
> Two-way Linkwitz-Riley (LR4) band splitter: `low` and `high` outputs that sum back flat, corner sweepable by CV.

| Property | Value |
|---|---|
| Category | Filters & EQ |
| Reference class | `Crossover` — `src/pysynthrack/modules/crossover.py` |
| Reference renderer | `_render_crossover` — `src/pysynthrack/audio/renderers/eq_filter.py` |
| Polyphony | Voice-aware on `in` (layout-deciding): each row has its own filter memory and both outputs take `in`'s layout. One corner for every row: a voice-buffer `freq_cv` is **summed** over its rows (the house collapse) before the block mean |
| Channels | Mono in → two mono outputs (`low`, `high`) |
| Latency | None added. Both branches carry the same LR4 phase shift (see Behaviour) |
| External resources | None |

## What it does
Splits one signal at a corner frequency into a low band and a high band with
4th-order Linkwitz-Riley slopes (24 dB/octave). The two bands are in phase
with each other at every frequency and add back to a flat magnitude, so the
bands can be processed separately (chorus only the highs, keep the sub dry,
follow each band with `audio_to_cv`) and recombined in a `combiner` without a
notch or bump at the corner.

## Inputs
| Port | Kind | Meaning, range & units | When unpatched |
|---|---|---|---|
| `in` | audio | Signal to split. | Both outputs are silence. The filter memory is kept as it was and resumes when re-patched. |
| `freq_cv` | cv | Moves the corner exponentially, read as the block mean: `corner = freq · 2^(cv_depth · cv)`, so 1 CV unit = `cv_depth` octaves (1 V/oct at the default). A voice buffer is summed over its rows first. | Corner is exactly `freq`. |

## Outputs
| Port | Kind | What it carries (range & units) |
|---|---|---|
| `low` | audio | `in` through the LR4 low-pass: unity passband, −6.02 dB at the corner, −24 dB/oct above. Same layout as `in`. |
| `high` | audio | `in` through the LR4 high-pass: unity passband, −6.02 dB at the corner, −24 dB/oct below. Same layout as `in`. |

## Parameters
| Key | Type | Default | Range / options | Unit | What it does |
|---|---|---|---|---|---|
| `freq` | float | `1000.0` | UI 20…20000; engine clamps the effective corner (after CV) to 20…0.45·fs | Hz | Crossover corner. |
| `cv_depth` | float | `1.0` | UI 0…4; engine unclamped | octaves per CV unit | Scales `freq_cv`. 0 disables the input without unpatching it. |

Legacy keys accepted on load (written back under the new name): `frequency` → `freq`.

## Behaviour
- **Response.** Each branch is two identical 2nd-order Butterworth sections
  (Q = 1/√2) in series at the corner. At a 1 kHz corner: `low` −0.5 dB at
  500 Hz and −24.8 dB at 2 kHz; `high` is the mirror image. A tone 3.3 octaves
  below the corner leaks about −80 dB into `high`.
- **Phase and sum.** `low` and `high` are exactly in phase with each other at
  every frequency. `low + high` is the input through a 2nd-order allpass at
  the corner: flat magnitude (to about 1e-13), phase falling from 0 to −360°
  (−180° at the corner). The sum is therefore not a copy of the input
  waveform, delayed or otherwise, but it sounds identical in level.
- `freq_cv` is read once per block (block mean, engine §3.5: a non-finite mean
  is "no modulation", exponent clipped to ±64), so the corner steps at block
  boundaries. Corner and parameter changes keep the filter memory.
- The clamp applies after modulation: a runaway CV pins the corner at 20 Hz
  or 0.45·fs, and the output stays finite (absurd `freq` values such as 1e9
  or 1e-4 included).
- A change of `in` layout (mono ↔ voice buffer, or a different row count)
  clears the filter memory.
- Non-finite input is not scrubbed: one NaN/inf sample turns both outputs NaN
  from that sample until the memory is cleared (a layout change, or the module
  being re-created).
- Block-size independent (bit-exact in practice; tests allow 1e-6), including
  single-sample blocks and a corner that changes every block.

## Node UI
Standard controls only: drag fields for `freq` (Hz, 20–20000) and `cv_depth`
(oct/unit, 0–4).

## Persistence
Both parameters are saved. Filter memory is runtime-only.

## Reconstruction notes
- Reference: four RBJ cookbook biquads (LP·LP, HP·HP) at Q = 1/√2, run in
  direct form I so the history carries cleanly across per-block coefficient
  changes.
- Invariants pinned by tests: a zero CV equals unpatched; CV +1 at depth 1
  equals a static corner of 2·`freq`, −1 equals ½·`freq`, +0.5 at depth 2
  equals 2·`freq`, and depth 0 equals unpatched; each branch is −6 dB at the
  corner; the recombined RMS matches the source's, under CV too; one active
  row of a voice buffer equals the mono render and silent rows stay exactly 0;
  a mono → voice → mono layout switch renders like a fresh module.
