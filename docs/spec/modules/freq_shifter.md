# `freq_shifter` — Freq Shifter
> Bode single-sideband frequency shifter: adds a fixed Hz offset to every partial, both sidebands out, with linear-Hz CV and feedback.

| Property | Value |
|---|---|
| Category | Effects |
| Reference class | `FreqShifter` — `src/pysynthrack/modules/freq_shifter.py` |
| Reference renderer | `_render_freq_shifter` — `src/pysynthrack/audio/renderers/colour.py` |
| Polyphony | Voice-aware on `in` (per-row quadrature filter, delay lines, feedback line and carrier phase; both outputs take `in`'s layout). `shift_cv`: mono is shared; a voice buffer with `in`'s row count is per row; any other row count (including a voice buffer into a mono `in`) is summed to mono and shared |
| Channels | Mono in; two mono outputs (the two sidebands) |
| Latency | 127 samples (≈2.9 ms at 44.1 kHz) on wet and the compensated dry whenever `mix` > 0; 0 at `mix` 0 |
| External resources | None |

## What it does
Where a pitch shifter multiplies frequencies, a frequency shifter **adds**
hertz: 100/200/300 Hz shifted up 50 Hz becomes 150/250/350 — inharmonic,
metallic. A few Hz gives slow phasing and shimmer, hundreds give bells and
robots, and feedback gives the endless barberpole glide. `out_up` and
`out_down` are mirror images; patch both to L/R for a wide stereo shimmer.

## Inputs
| Port | Kind | Meaning, range & units | When unpatched |
|---|---|---|---|
| `in` | audio | Signal to shift. | Both outputs are silence (mono). |
| `shift_cv` | cv | Linear Hz (not 1 V/oct), per sample: `shift_eff[n] = clamp(clamp(shift, ±2000) + shift_cv_depth · cv[n], ±fs/2)`. | `shift_eff = clamp(shift, ±2000)`. |

## Outputs
| Port | Kind | What it carries (range & units) |
|---|---|---|
| `out_up` | audio | Every partial moved **up** by `shift_eff` Hz (down for a negative shift), blended with the delayed dry by `mix`. Near unity gain for the wanted sideband. |
| `out_down` | audio | Every partial moved **down** by `shift_eff` Hz (the opposite sideband), same blend. |

## Parameters
| Key | Type | Default | Range / options | Unit | What it does |
|---|---|---|---|---|---|
| `shift` | float | `0.0` | −2000…+2000 (UI and engine clamp) | Hz | Offset added to every partial. Negative swaps the roles of the two outputs. 0 = both outputs are the input delayed 127 samples. |
| `shift_cv_depth` | float | `200.0` | UI 0…2000 | Hz per CV unit | Scales `shift_cv`; 0 disables it. |
| `mix` | float | `1.0` | 0…1 (engine clamps) | — | Dry/wet on both outputs: `(1 − mix) · in(n − 127) + mix · wet`. 0 = the input itself on both outputs. |
| `feedback` | float | `0.0` | 0…0.9 (UI and engine clamp) | — | Adds `feedback · out_up` (wet, from 127 samples earlier) to the input before shifting, so each pass returns 254 samples later shifted again — the barberpole comb. |

## Behaviour
- Sidebands: with x_d the input delayed 127 samples, x_h its 90°-shifted copy
  and φ the carrier phase (integrating `2π · shift_eff / fs` per sample, 0 at
  the first sample of a fresh module): `out_up = x_d·cos φ − x_h·sin φ`,
  `out_down = x_d·cos φ + x_h·sin φ`. The unwanted sideband is rejected by
  > 55 dB across the audio band.
- At `shift` 0 the wet equals the delayed dry exactly, so the blend is
  transparent (no combing).
- Feedback taps the wet `out_up`; the fed-back input drives both sidebands, so
  `out_down` carries the recirculation too. The dry in the blend is always the
  original `in`. Output stays bounded at the 0.9 maximum.
- **Neutral:** `mix` 0 returns the input bit for bit on both outputs with no
  latency and no state advance (raising `mix` again resumes from stale delay
  state — flagged with `distortion`).
- Block-size independent: exact without feedback, within ~1e-6 with it.
- Non-finite `shift_cv` poisons the carrier phase permanently (flagged);
  non-finite audio passes through (and recirculates under feedback).

## Node UI
Drags for `shift` (`%.0f Hz`) and `shift_cv_depth` (`Hz/unit`); sliders for
`feedback` (0…0.9) and `mix`.

## Persistence
All parameters are saved. Filter/delay/feedback memories and carrier phases
are runtime-only.

## Reconstruction notes
- Reference: 255-tap Hamming-windowed Type-III FIR Hilbert transformer
  (integer group delay 127 = the latency), quadrature oscillator rotation.
- Pinned: `mix` 0 exact dry on both outputs; shift 0 = delayed dry; up/down
  are single upper/lower sidebands at near-unity gain; negative shift swaps
  them; mix blends; `shift_cv` moves the shift, depth 0 disables; feedback
  bounded, clamped at 0.9, adds shifted copies; single row = mono; rows
  independent; block-size independence with and without feedback.
