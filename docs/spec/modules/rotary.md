# `rotary` — Rotary
> Leslie cabinet: crossover into a spinning horn and a counter-rotating drum, heard as tremolo + Doppler by two virtual mics.

| Property | Value |
|---|---|
| Category | Effects |
| Reference class | `Rotary` — `src/pysynthrack/modules/rotary.py` |
| Reference renderer | `_render_rotary` — `src/pysynthrack/audio/renderers/modfx.py` |
| Polyphony | Mono: a voice buffer on `in` or `fast` is summed to one signal first (a cabinet is one physical thing); inputs collapse independently |
| Channels | Mono in → stereo mics `out_l` / `out_r`, plus their mono sum `out` |
| Latency | The whole output is delayed by the rotors' centre delay `B = ceil(fs · (0.002 + 0.19/343))` samples — 113 samples (2.56 ms) at 44.1 kHz; the dry inside `mix` is matched to it exactly |
| External resources | None |

## What it does
Splits the input at `crossover`: treble to a horn, bass to a drum. Each rotor
spins, and two virtual mics hear, from each rotor, a tremolo (loud when the
mouth faces the mic) and a Doppler vibrato (a real moving delay as the mouth
approaches and recedes). The horn is light and quick; the drum turns at
0.85× the horn, lags badly on speed changes and spins the other way — the
two chasing each other after a speed flip is the Leslie sound. `speed`
selects chorale (slow), tremolo (fast) or the brake (stop).

## Inputs
| Port | Kind | Meaning, range & units | When unpatched |
|---|---|---|---|
| `in` | audio | The signal. | All three outputs are silence. |
| `fast` | gate | While patched it **is** the speed switch: the block's mean level > 0.5 → fast, otherwise slow (a 0/1 gate switches on its majority level within the block, at a block boundary). `speed` is ignored, so `stop` is unreachable. | `speed` decides. |

## Outputs
| Port | Kind | What it carries (range & units) |
|---|---|---|
| `out_l` | audio | Left mic (+ delay-matched dry per `mix`). |
| `out_r` | audio | Right mic (+ delay-matched dry per `mix`). |
| `out` | audio | `(out_l + out_r) / 2`, exactly. |

## Parameters
| Key | Type | Default | Range / options | Unit | What it does |
|---|---|---|---|---|---|
| `speed` | enum | `"slow"` | `"slow"`, `"fast"`, `"stop"`; anything else = `"slow"` | — | Rotor target: the slow or fast rate, or 0 (brake: both coast to rest and the image freezes wherever they stop). Ignored while `fast` is patched. |
| `slow_rate` | float | `0.7` | 0.1…3 | Hz | Horn rate on slow (chorale); the drum runs at 0.85× it. |
| `fast_rate` | float | `6.7` | 2…12 | Hz | Horn rate on fast (tremolo); the drum runs at 0.85× it. |
| `ramp` | float | `1.0` | 0.25…4 | × | Scales every spin-up / coast-down time constant. |
| `depth` | float | `0.7` | 0…1 | — | Tremolo + Doppler intensity. 0 = no motion: crossover + fixed delay only. |
| `spread` | float | `0.7` | 0…1 | × 90° | Mic angles ±`spread`·90° from the front: 0 = coincident (L = R), 1 = 180° apart (widest swirl). |
| `balance` | float | `0.0` | −1…1 | — | Horn gain `min(1, 1 + balance)`, drum gain `min(1, 1 − balance)`: −1 drum only, 0 both at unity, +1 horn only. |
| `crossover` | float | `800.0` | 100…4000 | Hz | Horn/drum split frequency. |
| `mix` | float | `1.0` | 0…1 | — | Dry/wet; the dry is the input delayed by exactly B samples. |

Each range is both the UI range and the engine clamp; a non-numeric value reads as the default.

## Behaviour
- **Rotor speed.** Each rotor's rate approaches its target exponentially,
  per sample, with time constant τ = base × `ramp`: horn 1.0 s up / 1.5 s
  down, drum 4.5 s up / 6.0 s down ("up" when the target is above the rate
  at the block start). Rotors start at rest when the module is created, so
  the first seconds are a spin-up to the selected speed.
- **Angles.** Horn `θ_h = +2π ∫ rate dt`, drum `θ_d = −2π ∫ rate dt`
  (counter-rotating), both starting at 0.
- **Per rotor and mic.** Rotor constants: radius r = 0.19 m (horn) / 0.14 m
  (drum), c = 343 m/s, AM depth a = 0.80 (horn) / 0.45 (drum). Mic angle
  μ = +`spread`·π/2 (L), −`spread`·π/2 (R). With `x = cos(θ − μ)`:
  - gain = `1 − a · depth · (1 − x)/2` (1 facing the mic, `1 − a·depth` facing away);
  - delay = `B − (r/c)·fs · depth · x` samples, read fractionally — a swing
    of ±24.4 samples (±0.55 ms) for the horn (≈ ±40 cents at 6.7 Hz,
    `depth` 1) and ±18 samples for the drum.
- `mic_c = horn_gain · horn_c + drum_gain · drum_c` (the `balance` gains);
  for `mix` < 1, `out_c = (1 − mix) · dry + mix · mic_c`.
- At `depth` 0 both mics are identical and the magnitude is flat (the two
  crossover bands sum to an allpass: phase-rotated, not sample-identical),
  delayed B samples.
- Parameters are read once per block; rotor rates and angles are per sample.
  A `crossover` change keeps the filter memory. Exactly block-size
  independent, including block-size changes.

## Node UI
Standard controls: a dropdown for `speed` labelled "speed (or gate)", drag
fields for `slow_rate`, `fast_rate` (Hz) and `crossover` (Hz), sliders for
`ramp` ("× time"), `depth`, `spread`, `mix` and `balance` ("drum < > horn").

## Persistence
All parameters above are saved in the patch. Rotor rates and angles, the
delay history and crossover memory are runtime-only.

## Reconstruction notes
- Reference: 4th-order Linkwitz–Riley crossover (two cascaded Butterworth
  biquads per band — the `crossover` module's design); linearly
  interpolated delay reads.
- Invariants pinned by tests: `mix` 0 = the input delayed exactly B samples,
  bit-exact; `spread` 0 → L = R = `out`; `out` = (L + R)/2 bit-exact; `stop`
  + `depth` 0 is flat within ±0.5 dB per band; horn AM trough ≈ 20 % of the
  crest at `depth` 1; `fast` gate at 40 % duty reads slow, 60 % fast;
  bit-identical at 64 / 128 / 512 / 1000 and irregular block sequences over
  4 s.
