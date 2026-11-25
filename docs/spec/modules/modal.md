# `modal` — Modal
> Bank of tuned resonators (bar, bell, membrane, string) rung by any audio on `excite`; 1 V/oct pitch, stereo mode spread.

| Property | Value |
|---|---|
| Category | Sources |
| Reference class | `Modal` — `src/pysynthrack/modules/modal.py` |
| Reference renderer | `_render_modal` — `src/pysynthrack/audio/renderers/physical.py` |
| Polyphony | Voice-aware: if `excite` or `pitch_cv` is a voice buffer, one independent bank per slot, as many as the larger slot count of the two; a mono input (or one with fewer slots, from its first slot) is shared by the banks it lacks (engine §5.4) — a mono strike into an N-slot `pitch_cv` rings N banks, each at its own pitch |
| Channels | Mono `out`; `out_l` / `out_r` place each mode in the stereo field (identical to `out` at `spread` 0) |
| Latency | None |
| External resources | None |

## What it does
The "body" half of physical modelling: where `pluck` is a string you pluck, this is an object
you strike. Feed a click, a noise burst through a VCA, a drum or a whole mix into `excite`, and
a bank of resonators rings at `f0 × ratio[i]` like the modes of a xylophone bar, a bell, a
drumhead or a string. Short input strikes; sustained input bows or blows the body.

## Inputs
| Port | Kind | Meaning, range & units | When unpatched |
|---|---|---|---|
| `excite` | audio | The strike / breath; any signal. | Silence; all resonator state is discarded. |
| `pitch_cv` | cv | 1 V/oct, C4 = 0 V: lowest-mode frequency f0 = 261.6256 · 2^cv Hz, clamped 20 Hz…0.45·sample-rate. Read once per block (mean). | C4 (261.63 Hz). |

## Outputs
| Port | Kind | What it carries (range & units) |
|---|---|---|
| `out` | audio | Sum of all modes × `level`; same voice layout as the inputs. Before `level`, a unit impulse rings with a peak of at most ≈ 1 (≈ 0.6–0.9 typical). |
| `out_l` | audio | Left mix of the modes placed by `spread`; equals `out` exactly at `spread` 0. |
| `out_r` | audio | Right mix; equals `out` exactly at `spread` 0. |

## Parameters
| Key | Type | Default | Range / options | Unit | What it does |
|---|---|---|---|---|---|
| `material` | enum | `"bar"` | `"bar"`, `"bell"`, `"membrane"`, `"string"` | — | Mode-ratio table (Behaviour). Any other value acts as `"string"`. |
| `modes` | int | `12` | 4…24 | count | Number of resonators (the first N ratios of the table). |
| `decay` | float | `2.0` | 0.1…30 | s | t60 of the lowest mode. |
| `decay_tilt` | float | `0.5` | 0…1 | — | Higher modes die faster: mode t60 = `decay / (1 + 3·decay_tilt·(r − 1))`, at least 0.01 s. 0 = all equal (glassy), 1 = woody. |
| `brightness` | float | `0.5` | 0…1 | — | Mode-gain tilt `∝ r^(2·(brightness − 0.5))`: 0.5 flat, 0 dark (∝ 1/r), 1 bright (∝ r). |
| `inharm` | float | `0.0` | 0…1 | — | Stretches the ratios upward: r → `r^(1 + 0.3·inharm)` (the lowest mode stays put). |
| `level` | float | `0.5` | UI 0…1; engine applies it unclamped | × (linear) | Output level, all outputs. |
| `position` | float | `0.0` | 0…1 | fraction along the body | Strike position: each mode's gain × `|sin(π·r·position)|`, then the gains are renormalised (thinner, not quieter). 0 = off; if every mode would be nulled (1.0 on `string`), off. |
| `mallet` | float | `0.0` | 0…1 | — | Mallet softness: one-pole lowpass on `excite` with cutoff `f0 · 2^(6·(1 − mallet))` (capped at 0.45·sr) — tracks the pitch. 0 = raw input (off), 1 = cut at the fundamental. |
| `spread` | float | `0.0` | 0…1 | — | How far the modes are spread across `out_l` / `out_r` (Behaviour). |

## Behaviour
- **Ratio tables** (normalised so the lowest mode is 1 and sits at f0):
  - `bar` (free-free bar, ∝ β²): 1, 2.7565, 5.4039, 8.933, 13.344, 18.638, … (β = 4.7300,
    7.8532, 10.9956, 14.1372, 17.2788, then (k + 1.5)·π for k = 5, 6, …).
  - `bell`: 1, 2, 2.4, 3, 4, 5, 5.34, 6, 6.7, 8, then each next = previous + 1 + 0.12·n (n = 0,
    1, …): 9, 10.12, 11.36, … (hum, prime, tierce, quint, nominal…; f0 is the hum).
  - `membrane`: zeros of the Bessel functions J0…J8 (eight each), sorted, ÷ j0,1:
    1, 1.5933, 2.1355, 2.2954, 2.6531, 2.9173, 3.1555, 3.5001, …
  - `string`: 1, 2, 3, … (harmonics).
- **Gains:** after `brightness` and `position`, normalised to sum 1. Each resonator is
  strike-normalised (impulse-response peak ≈ its gain, independent of decay), so a unit impulse
  peaks at most ≈ 1. Sustained input near a mode frequency builds up far louder — full-scale noise
  into a long-decay bell can reach tens to hundreds.
- **High modes:** a mode at or above 0.45·sample-rate is silent (dropped, never aliased) and its
  ring discarded.
- **Spread:** mode i (i = 0, 1, …) sits at `pan = spread · (2·frac(i·φ) − 1)`, φ = (√5 − 1)/2;
  equal-power gains `L = √2·cos θ`, `R = √2·sin θ` with `θ = (pan + 1)·π/4` — a centred mode is
  unity in both outs, a fully panned one √2 in its side. At `spread` 1 the pattern starts −1 (the
  lowest mode hard left), +0.236, −0.528, +0.708, −0.056, … `out` is unaffected by `spread`.
- **Pitch** is block-rate: modes retune in place at block boundaries, keeping their ring.
  Non-finite pitch reads as C4. `mallet` keeps per-voice state and its cutoff follows each block's
  pitch, so a soft mallet sounds equally soft across the keyboard.
- **Live edits** apply from the next block; lowering `modes` discards the removed modes' ring
  (raising it again does not bring it back).
- **Rung out:** a voice whose `excite` block peak is < 1e-9 and whose ring has decayed below
  ~1e-7 outputs exact zeros.

## Node UI
Standard controls: `material` dropdown, `modes` integer slider 4…24, `decay` drag 0.1…30 s, the
0…1 params sliders, labelled "position (strike, 0 = off)", "mallet (0 hard .. 1 soft)",
"spread (stereo, out_l/r)".

## Persistence
All parameters are saved. Resonator and mallet state are runtime-only.

## Reconstruction notes
- Reference: parallel two-pole resonators, pole radius `10^(−3/(sr·t60))` at angle 2π·f/sr, input
  gain `gain·sin θ`; the mallet is a one-pole lowpass with coefficient `1 − e^(−2π·fc/sr)`.
- Invariants pinned by tests: ratio tables as above; lowest-mode t60 ≈ `decay`; one slot of a
  voice-buffer input matches mono; block-size independent at constant pitch; `position` / `mallet` /
  `spread` at 0 render identically to their absence; with `spread` on, `out` is unchanged and each
  mode's L² + R² = 2 × its mono power.
