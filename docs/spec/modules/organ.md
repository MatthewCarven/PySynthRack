# `organ` — Organ
> Nine-drawbar additive tonewheel organ voice: gate-articulated sine partials, key click, single-trigger percussion and the scanner vibrato/chorus.

| Property | Value |
|---|---|
| Category | Sources |
| Reference class | `Organ` — `src/pysynthrack/modules/organ.py` |
| Reference renderer | `_render_organ` — `src/pysynthrack/audio/renderers/oscillators.py` |
| Polyphony | Voice-aware on `pitch_cv` and `gate`: one organ voice per row. Row count = the larger of the two inputs' row counts; a shorter voice buffer lends its row 0 to the rows it lacks; a mono input is shared. Output is a voice buffer if either input is one, else mono. Percussion is one module-wide generator (lands on row 0); the scanner phase is shared, its delay line per row |
| Channels | Mono |
| Latency | None with `vibrato` `"off"`; the scanner's wet path is its own swept 0.1…1.6 ms delay (the effect itself, no compensation) |
| External resources | None |

## What it does
A Hammond-style organ you play from any pitch/gate pair (`cv_keyboard`,
`midi_input`, `chord`): nine sine partials at the classic drawbar footages,
no envelope — the key is the articulation — plus the three tonewheel
signatures: key click, the from-silence percussion register, and the scanner
vibrato/chorus.

## Inputs
| Port | Kind | Meaning, range & units | When unpatched |
|---|---|---|---|
| `pitch_cv` | cv | 1 V/oct, 0 V = C4 (261.6256 Hz). Read **once per block per row** as the block mean: `f = 261.6256 · 2^mean` (exponent clipped ±64; non-finite → 0). External vibrato therefore steps at block rate. | Every row plays C4. |
| `gate` | gate | Key down/up per row (high > 0.5, edges per sample). Rising edge: ramp up, key click, possible percussion; falling edge: ramp down, softer click. | Output is silence and **all state is discarded** (phases, clicks, scanner clock). |

## Outputs
| Port | Kind | What it carries (range & units) |
|---|---|---|
| `out` | audio | The organ: partials × `level` / √max(1, Σgain²) × gate ramp, plus clicks and percussion, through the scanner. Peak ≈ 0.72 at the defaults. Mono or a voice buffer. |

## Parameters
| Key | Type | Default | Range / options | Unit | What it does |
|---|---|---|---|---|---|
| `bar1` | int | `8` | 0…8 (engine truncates to integer, clamps; non-numeric → 0) | step | 16′ drawbar — partial at 0.5 × pitch. |
| `bar2` | int | `8` | 0…8 | step | 5⅓′ — 1.5 × pitch. |
| `bar3` | int | `8` | 0…8 | step | 8′ — 1 × pitch (the fundamental). |
| `bar4` | int | `0` | 0…8 | step | 4′ — 2 × pitch. |
| `bar5` | int | `0` | 0…8 | step | 2⅔′ — 3 × pitch. |
| `bar6` | int | `0` | 0…8 | step | 2′ — 4 × pitch. |
| `bar7` | int | `0` | 0…8 | step | 1⅗′ — 5 × pitch. |
| `bar8` | int | `0` | 0…8 | step | 1⅓′ — 6 × pitch. |
| `bar9` | int | `0` | 0…8 | step | 1′ — 8 × pitch. |
| `click` | float | `0.3` | 0…1 (engine clamps) | — | Key-click amount: burst peak scale `0.15 · click` on press, half that on release. **Not scaled by `level`.** |
| `perc` | enum | `"off"` | `"off"`, `"2nd"`, `"3rd"` | — | Percussion harmonic: 2 × or 3 × the struck pitch. Any other value = off. |
| `perc_decay` | enum | `"fast"` | `"fast"`, `"slow"` | — | Percussion decay: −60 dB in 0.3 s / 1.0 s. Any other value = fast. |
| `perc_level` | float | `0.7` | 0…1 (engine clamps) | — | Percussion strike amplitude, × `level`. |
| `vibrato` | enum | `"off"` | `"off"`, `"v1"`, `"v2"`, `"v3"`, `"c1"`, `"c2"`, `"c3"` | — | Scanner: V = vibrato (wet only), C = chorus (`0.5·dry + 0.5·wet`); digit = depth. Any other value = off. |
| `level` | float | `0.5` | UI 0…1; engine unclamped | linear | Output level of partials and percussion. |

## Behaviour
- **Drawbar law:** gain = `10^(−3·(8 − bar)/20)` (≈3 dB per step, 8 = unity,
  0 = silent). Partials summed, then × `level / √max(1, Σ gain²)` — constant RMS,
  so more bars change timbre more than level. A partial at or above Nyquist is
  muted for that row/block; the normaliser still counts it (no level jump).
- **Phase:** partials of a row start at phase 0 when the module's state is
  created and then free-run (never reset by keys); a pitch change continues
  from the current phase. Idle rows keep ageing.
- **Gate ramp:** linear, ≈1 ms (`round(fs·0.001)` samples), integer-stepped,
  reaching exactly 1 and 0 — a held note is bit-transparent, release ends in
  exact silence, a retrigger mid-ramp continues from the current level.
- **Key click:** on every rising edge a 4 ms burst (differentiated noise with a
  ≈0.8 ms exponential decay) at `0.15·click`, on every falling edge the same at
  half scale; deterministic per (module, row, hit number). Added after the
  gate ramp; overlapping bursts sum.
- **Percussion:** one generator per module. It fires on a rising edge only if
  **no row's gate was high on the previous sample**, so legato notes and chord
  additions never re-fire it. The strike is a sine at 2×/3× the struck row's
  block pitch (simultaneous presses: the lowest row), starting at phase 0 with
  amplitude `perc_level · level`, decaying exponentially (T60 per
  `perc_decay`), cut to 0 below 1e-6, independent of the key release, always
  added to **row 0**. A new strike replaces a ringing one; a strike above
  Nyquist is skipped; switching `perc` off lets a ringing strike finish.
- **Scanner:** a swept delay on each row's finished sum (partials, click,
  percussion). Rate 412/60 ≈ 6.867 Hz; sweep shape `arcsin(0.98·sin 2πφ) /
  arcsin(0.98)` (rounded triangle); delay = `A·(1 + sweep) + m`, m = max(2
  samples, 0.1 ms); A chosen so the pitch deviation is ±13 / ±26 / ±41 cents
  for depth 1 / 2 / 3 (delay swing 0.49 / 0.98 / 1.54 ms peak-to-peak). The
  sweep phase is the module's sample clock, running even while `off`, so
  switching on joins the sweep in progress. Every `vibrato` change crossfades
  dry gain, wet gain and depth linearly over 40 ms (click-free); after fading
  back to `off` the output is the dry signal exactly.
- Renders are bit-exact at any block size (and across block-size changes),
  scanner included. A change of row count or sample rate resets all state.

## Node UI
- **Drawbar bank:** nine vertical integer faders 0…8 (up = louder, unlike the
  hardware), footage label under each (`16'`, `5 1/3'`, `8'`, `4'`, `2 2/3'`,
  `2'`, `1 3/5'`, `1 1/3'`, `1'`), tooltip `<footage> (drawbar <n>)`.
- Dropdowns for `perc`, `perc_decay`, `vibrato`; sliders for `click`,
  `perc_level`, `level`.

## Persistence
All parameters are saved. Phases, ramps, click tails, the percussion strike,
the scanner line and clock are runtime-only.

## Reconstruction notes
- Reference: additive sines; scanner = modulated fractional delay (linear
  interpolation) after the voice sum; percussion = one decaying sine.
- Pinned: a lone 8′ bar at 8 with click 0 equals the sine oscillator at
  261.6256 Hz, amp = `level`, sample for sample after the ramp (10 s); 3 dB
  law; footage ratios; constant-RMS normalisation; Nyquist masking; click 0
  onset is ramped; release reaches exact 0; percussion from silence only,
  2nd/3rd harmonic, fast/slow decay; a single row equals mono; rows
  independent; block-size exactness with and without the scanner (every
  setting, 4 s at 48 kHz); C = average of V and dry; scanner phase survives
  off → on; `off` never touches the signal.
