# `tilt_eq` — Tilt EQ
> One-knob spectral seesaw about a pivot: lows up and highs down by the same dB (or the reverse), CV-controllable.

| Property | Value |
|---|---|
| Category | Filters & EQ |
| Reference class | `TiltEQ` — `src/pysynthrack/modules/tilt_eq.py` |
| Reference renderer | `_render_tilt_eq` — `src/pysynthrack/audio/renderers/eq_filter.py` |
| Polyphony | Voice-aware on `in` (layout-deciding): each row has its own filter memory. One tilt for every row: a voice-buffer `tilt_cv` is **averaged** over its rows and the block |
| Channels | Mono |
| Latency | None |
| External resources | None |

## What it does
Tilts the whole spectral balance about `pivot`, with no bands to set:
positive tilt warms the sound (lows up, highs down), negative brightens it.
`tilt_cv` makes brightness voltage-controlled: an LFO breathes the sound
dark ↔ bright, an envelope follower opens the top end with the dynamics, a
sequencer lane steps the timbre per note.

## Inputs
| Port | Kind | Meaning, range & units | When unpatched |
|---|---|---|---|
| `in` | audio | Signal to tilt. | Output is silence; the filter memory is kept and resumes when re-patched. |
| `tilt_cv` | cv | Adds to the tilt in dB, block mean over the block and all rows: `tilt_eff = clamp(tilt + cv_depth · cv, −18, +18)`. Rising CV = lows up, highs down. | `tilt_eff = clamp(tilt, −18, +18)`. |

## Outputs
| Port | Kind | What it carries (range & units) |
|---|---|---|
| `out` | audio | The tilted signal; same layout as `in`. |

## Parameters
| Key | Type | Default | Range / options | Unit | What it does |
|---|---|---|---|---|---|
| `pivot` | float | `1000.0` | UI 20…20000; engine clamps 20…0.45·fs | Hz | The seesaw's centre; the response stays ≈ 0 dB there. |
| `tilt` | float | `0.0` | UI −12…12; engine clamps the effective tilt (after CV) to ±18 | dB | What the lows gain and the highs lose; the total low ↔ high spread is twice this. 0 = exact passthrough. |
| `cv_depth` | float | `6.0` | UI 0…18; engine unclamped | dB per CV unit | Scales `tilt_cv` (a ±1 LFO seesaws ±6 dB by default). 0 disables the input. |

## Behaviour
- **Response:** an RBJ low shelf of +`tilt_eff` dB and an RBJ high shelf of
  −`tilt_eff` dB, both cornered at `pivot` with shelf slope S = 1, in series.
  Far below the pivot the gain is +`tilt_eff`, far above it −`tilt_eff`; at
  the pivot each shelf sits at half its gain, so they cancel to ≈ 0 dB. At
  `tilt` +6, pivot 1 kHz: +6.0 dB at 60 Hz, −6.0 dB at 12 kHz, ≈ 0 dB at
  1 kHz.
- `tilt_eff` = 0 is a bit-exact passthrough (mono and voice buffers).
- The CV adds in dB: a +1 CV at depth 6 renders bit-identically to `tilt` +6.
  It is read once per block (block mean, engine §3.5; a non-finite mean is
  "no modulation"), so the tilt steps at block boundaries; changes keep the
  filter memory.
- A change of `in` layout clears the memory. Non-finite input is not
  scrubbed: one NaN/inf sample turns the output NaN from then on, until the
  memory is cleared.
- Block-size independent (bit-exact in practice) at constant settings.

## Node UI
Standard controls only: a drag field for `pivot` (Hz, 20–20000), a slider for
`tilt` (−12…12 dB) and a drag field for `cv_depth` (dB/unit, 0–18).

## Persistence
All three parameters are saved. Filter memory is runtime-only.

## Reconstruction notes
- Reference: the `loudness` module's RBJ shelf pair, both shelves at the
  pivot with mirrored gains (direct form I).
- Invariants pinned by tests: ±6 dB (within 0.3 dB) at 60 Hz / 12 kHz for
  ±6 dB tilt; within 0.5 dB at the pivot for tilts −8, +6, +12; moving the
  pivot moves the null; CV at depth 6 equals the static tilt bit-exact; depth
  0 equals unpatched; 12 + a 12 dB push equals a static 18; blocks of 512 and
  2048 identical; one voice row equals the mono render.
