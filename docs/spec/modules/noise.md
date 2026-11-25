# `noise` — Noise
> White, pink, brown or violet noise, RMS-matched, optionally seeded for repeatable streams; the same signal on an audio and a CV jack.

| Property | Value |
|---|---|
| Category | Sources |
| Reference class | `Noise` — `src/pysynthrack/modules/noise.py` |
| Reference renderer | `_render_noise` — `src/pysynthrack/audio/renderers/mod_sources.py` |
| Polyphony | Mono source. A voice-buffer `amp_cv` turns the output into a voice buffer with the same rows: the **same** noise stream in every row, each scaled by its own row of the CV |
| Channels | Mono |
| Latency | None |
| External resources | None |

## What it does
A random-signal source. Use `out` as audio (hats, snares, wind, breath, surf
through filters) and `cv` as modulation (the classic random voltage for
`sample_hold`). Both jacks carry the identical stream. `color` picks the
spectral tilt; every colour has the same RMS level, so `amp` means the same
thing for all four.

## Inputs
| Port | Kind | Meaning, range & units | When unpatched |
|---|---|---|---|
| `amp_cv` | cv | Linear level, **per sample**, applied after the colour filter: `out = noise · amp · amp_cv[n]` (a negative CV inverts). No depth knob (it is a multiplier). A voice buffer gives a voice-buffer output, as in Polyphony. | Unity. |

## Outputs
| Port | Kind | What it carries (range & units) |
|---|---|---|
| `out` | audio | The noise. White is bounded to ±`amp`; other colours as in the table below. |
| `cv` | cv | Sample for sample the same signal as `out`. |

## Parameters
| Key | Type | Default | Range / options | Unit | What it does |
|---|---|---|---|---|---|
| `color` | enum | `"white"` | `"white"`, `"pink"`, `"brown"`, `"violet"` | — | Spectral tilt (table below). Any other value gives white. |
| `corner` | float | `10.0` | UI 2…40; engine clamps 2…40 (a non-finite or unreadable value gives 10) | Hz | **Brown only:** where its −6 dB/oct roll-off starts (flat below). Lower values give more slow wander. The level does not change with it. The other colours ignore it. |
| `amp` | float | `1.0` | UI 0…1; engine unclamped | linear | Level on both jacks. |
| `seed` | int | `0` | UI 0…999999; **a negative value raises an error** in the reference (flagged) | — | 0 = unseeded (a different stream every run). N ≥ 1 = a private generator: the same stream every run and at every block size. |

| Colour | Spectrum | Level & peaks (× `amp`) |
|---|---|---|
| white | flat; independent samples, uniform in [−1, 1) | RMS ≈ 0.577; hard-bounded at ±1 |
| pink | −3 dB/octave | RMS matched to white; peaks reach ≈ ±2 over seconds |
| brown | flat below `corner`, −6 dB/octave from about an octave above it | RMS matched to white (within ≈ 0.3 dB at any corner); peaks ≈ ±2 |
| violet | +6 dB/octave (first difference of white) | RMS matched to white; bounded at ±√2 |

## Behaviour
- **One stream per module.** Every colour is the module's white stream through a
  filter. The filter's memory carries across blocks, so the spectrum is seamless
  and a seeded stream is identical at every block size, for every colour.
- **Seed.**
  - `0` draws from the engine-wide unseeded generator.
  - N ≥ 1 is a generator keyed by the seed alone: two modules with the same seed
    produce the **same** stream (correlated stereo); different seeds give
    independent streams.
  - Changing the seed restarts the stream from the new seed's beginning, so going
    back to an earlier seed replays it from the top. Going through 0 and back
    also restarts.
- **Colour switch:** the newly selected colour's filter starts from rest (the
  other colours' memories are dropped).
- **`corner` change** (between blocks): the brown filter's memory is rescaled to
  the new level, so a sweep changes the tilt without a bang.
- Non-finite `amp_cv` values pass through to the output (not scrubbed).
- Parameter edits take effect at the next block.

## Node UI
Standard controls:
- a `color` dropdown (the four colours);
- a `corner` drag labelled "corner (brown only)" (2…40, `%.1f Hz`);
- an `amp` slider (0…1);
- a `seed` integer drag.

## Persistence
All parameters are saved. Generator and filter memories are runtime-only. A
seeded module reproduces its stream after a reload; seed 0 does not.

## Reconstruction notes
- Reference filters (each scaled to white's RMS): pink = 3rd-order pinking
  filter (music-dsp coefficients); brown = one-pole leaky integrator, pole
  1 − 2π·`corner`/fs, gain √(1 − pole²); violet = first difference × 1/√2.
- Invariants pinned by tests:
  - the default settings (seed 0, `corner` 10) render bit for bit as the
    plain filter formulas above;
  - an unpatched `amp_cv` equals a constant 1;
  - seeded streams are bit-exact at 64 vs 512 for every colour and corner;
  - the same seed gives the same stream on two modules;
  - colour switches drop stale filter state.
- Seeded draws come from a PCG64 generator; a port reproduces "deterministic
  per seed", not the reference's exact samples.
