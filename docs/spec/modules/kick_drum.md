# `kick_drum` — Kick Drum
> Pitch-envelope kick: a sine diving from `freq_start` to `freq_end`, with click transient, drive, velocity and 1 V/oct tuning.

| Property | Value |
|---|---|
| Category | Sources |
| Reference class | `KickDrum` — `src/pysynthrack/modules/drums.py` |
| Reference renderer | `_render_kick` — `src/pysynthrack/audio/renderers/physical.py` |
| Polyphony | Mono (one drum). A voice-buffer `trigger` is summed over its slots before edge detection; a voice-buffer `vel` or `pitch_cv` collapses to its largest slot value at the edge sample. Each input collapses on its own, so slot counts never interact |
| Channels | Mono |
| Latency | None — a hit starts on its edge sample |
| External resources | None |

## What it does
The classic analog-style kick. Each trigger synthesizes one complete hit: a sine whose pitch
dives exponentially from `freq_start` to `freq_end` (time constant `bend`) under an exponential
amplitude decay, plus an optional 2 ms noise click and tanh drive. `vel` gives accents (a soft
hit stays clean, a hard one saturates); `pitch_cv` lets a sequencer play a tuned bass-drum line.

## Inputs
| Port | Kind | Meaning, range & units | When unpatched |
|---|---|---|---|
| `trigger` | gate | Each rising edge (crossing above 0.5) fires a complete hit. | No hits (a sounding hit plays out). |
| `vel` | cv | Hit level `max(0, vel)` from the edge sample, latched; applied before `drive`. Above 1 is honoured (and drives harder); ≤ 0 is a silent hit (it still fades out the sounding hit). | 1. |
| `pitch_cv` | cv | 1 V/oct transposition from the edge sample, latched for the hit: adds `12 · cv` semitones to `tune`, shifting both frequencies. Not range-limited (Behaviour). | No transposition beyond `tune`. |

## Outputs
| Port | Kind | What it carries (range & units) |
|---|---|---|
| `out` | audio | The kick × `level`. Before `level` the body peaks at ≈ 1 (velocity 1), plus up to 0.8·`click` of noise in the first 2 ms; `drive` maps a full-scale peak to exactly 1. |

## Parameters
| Key | Type | Default | Range / options | Unit | What it does |
|---|---|---|---|---|---|
| `freq_start` | float | `180.0` | 100…400 | Hz | Pitch at the start of the hit. |
| `freq_end` | float | `50.0` | 30…80 | Hz | Pitch the body settles on. |
| `bend` | float | `40.0` | 5…200 | ms | Time constant of the exponential pitch dive. |
| `decay` | float | `350.0` | 50…1500 | ms | Amplitude t60. |
| `click` | float | `0.3` | 0…1 | — | Level of a 2 ms zero-mean noise transient at the attack. |
| `drive` | float | `0.0` | 0…1 | — | Saturation `tanh(g·x) / tanh(g)` with `g = 1 + 6·drive`; 0 = clean. |
| `tune` | float | `0.0` | −12…12 | st | Shifts both frequencies. |
| `level` | float | `0.7` | UI 0…1; engine applies it unclamped | × (linear) | Output level; acts live, also on a hit already sounding. |

UI and engine ranges agree for every param except `level`.

## Behaviour
- **The hit:** with `k = 2^((tune + 12·pitch_cv)/12)`, `fs = freq_start·k`, `fe = freq_end·k`,
  `τ = bend`: instantaneous frequency `f(t) = fe + (fs − fe)·e^(−t/τ)`, phase its exact integral
  from 0 (the sine starts at zero; no DC); amplitude `e^(−t·ln(1000)/decay)`. The click is
  uniform noise over the first 2 ms, mean removed, × 0.8·`click`, added to the body. Then ×
  velocity, then `drive`. The hit stops after `decay·4/3 + 4·bend` (envelope ≈ −80 dB).
- **Latched per hit:** each hit is built whole at its edge from that moment's settings — knob
  moves (except `level`) and CV changes affect only later hits.
- **Retrigger:** a new hit fades the sounding one out linearly over 2 ms while the new one starts
  (they overlap and sum), so rapid triggers never click.
- **Voice-buffer sources:** a summed `trigger` means a second key pressed while another is held
  does not retrigger. `vel` takes the loudest slot (idle slots read 0). `pitch_cv` also takes the
  largest slot value — on a keyboard bus that is the highest pitch any slot holds (never-used
  slots read 0 V = C4, released ones keep their last note), not necessarily the key just struck.
- **Unguarded pitch:** `pitch_cv` is not clipped — an absurd value (≈ 1e6) makes the reference's
  hit computation fail with an overflow error, which silences the whole engine until the next
  compile (engine §6.8); a non-finite value gives a NaN hit. A port should clip the exponent.
- **Determinism:** the click noise is seeded per (module, hit count): renders repeat exactly and
  are block-size independent.

## Node UI
Standard controls: drag fields with units ("%.0f Hz", "%.0f ms") for the frequencies and times;
`tune` drag "%.1f st"; `click`, `drive`, `level` sliders 0…1.

## Persistence
All parameters are saved. Sounding hits and the hit counter are runtime-only.

## Reconstruction notes
- Reference synthesizes each hit in closed form (analytic exponential-sweep phase, exponential
  envelope, plain non-oversampled tanh).
- Invariants pinned by tests: the rendered hit equals the closed form; the tail settles on
  `freq_end`; no DC; `pitch_cv` +1 equals `tune` +12; velocity scales a clean hit linearly and a
  driven one sub-linearly; a hit keeps its pitch while the CV moves; block-size independent.
