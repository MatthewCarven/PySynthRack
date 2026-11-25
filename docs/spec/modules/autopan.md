# `autopan` — Autopan
> Panner with its own LFO: places a mono source or balances a stereo pair; free-running or clock-synced; tremolo blend.

| Property | Value |
|---|---|
| Category | Routing & VCA |
| Reference class | `Autopan` — `src/pysynthrack/modules/autopan.py` |
| Reference renderer | `_render_autopan` — `src/pysynthrack/audio/renderers/cv_routing.py` |
| Polyphony | Mono. `in_l`, `in_r`, `rate_cv` and `clock` are summed over their rows (the house collapse; panning is linear, so panning the mix pans every voice). `pan_cv` uses the **mean** of its rows, per sample. The outputs are a mono pair |
| Channels | One or two inputs; stereo out (`out_l`/`out_r`) |
| Latency | None |
| External resources | None |

## What it does
A stereo motion stage you can place anywhere in the chain, before the delay
or the reverb. An internal LFO swings the pan position around `pan`. It
runs free at `rate`, or locked to a clock so that one L → R → L cycle takes
`division` ticks. `tremolo` shifts the right side's LFO phase, morphing the
autopan into a mono tremolo.

## Inputs
| Port | Kind | Meaning, range & units | When unpatched |
|---|---|---|---|
| `in_l` | audio | Left input, or the mono source when it is the only one cabled. | See the cabling modes in Behaviour. |
| `in_r` | audio | Right input, or the mono source when it is the only one cabled. | See the cabling modes. |
| `pan_cv` | cv | Added to the position per sample, 1:1 with no depth knob (a ±1 LFO sweeps the whole field). A non-finite sample reads as 0. | No offset. |
| `rate_cv` | cv | LFO rate, read **once per block**: `rate_eff = clamp(rate · 2^(cv_depth · m), 0.01, 20)`, where m is the block mean (non-finite → 0) and the exponent is clipped to ±64. Ignored while the clock lock holds. | `rate_eff = rate`. |
| `clock` | gate | Tempo sync. Rising edges (> 0.5) set the period: one LFO cycle = `division` × the interval between the last two edges. | Free-running at `rate_eff`. |

## Outputs
| Port | Kind | What it carries (range & units) |
|---|---|---|
| `out_l` | audio | Left: source × left gain. |
| `out_r` | audio | Right: source × right gain. |

## Parameters
| Key | Type | Default | Range / options | Unit | What it does |
|---|---|---|---|---|---|
| `pan` | float | `0.0` | −1…1 (UI and engine) | pan units | Manual position (−1 hard left, +1 hard right); the centre of the swing. |
| `depth` | float | `0.7` | 0…1 (UI and engine) | pan units | LFO swing. 0 = a static panner. |
| `rate` | float | `0.5` | 0.01…20 (UI and engine) | Hz | Free-running LFO rate; also used until the clock locks. |
| `shape` | enum | `"sine"` | `"sine"`, `"triangle"`, `"square"` | — | LFO shape (formulas below). Unknown → `"sine"`. |
| `tremolo` | float | `0.0` | 0…1 (UI and engine) | half-cycles | Phase offset of the right side: it reads the LFO `tremolo/2` cycles ahead of the left. 0 = autopan, 1 = mono tremolo. |
| `law` | enum | `"power"` | `"power"`, `"compromise"`, `"linear"` | — | Mono placement law: centre at −3.01, −4.52 or −6.02 dB. Not used for a stereo pair. Unknown → `"power"`. |
| `division` | float | `4.0` | 0.25…64 (UI and engine) | clock ticks per cycle | Cycle length while clocked (4 = one swing per bar of four, 0.5 = ping-pong on eighths). |
| `cv_depth` | float | `1.0` | UI 0…4; engine clamps ±16 | octaves per CV unit | Scales `rate_cv`. 0 disables it. |

A non-numeric or non-finite number reads as that parameter's default.

## Behaviour
- **Position**, per sample φ = LFO phase in cycles:
  `p_L = clamp(pan + pan_cv + depth · lfo(φ), −1, 1)`;
  `p_R` uses `lfo((φ + tremolo/2) mod 1)` (and equals `p_L` at `tremolo` 0).
  The clamp comes after the sum, so a swing past a wall flattens there.
- **LFO shapes** (all in phase: 0 at φ = 0, rising, +1 at ¼):
  - `sine`: `sin(2πφ)`.
  - `triangle`: `tri(φ) = 1 − 4·|((φ + ¼) mod 1) − ½|`, moving at constant
    speed between corners at ¼ and ¾.
  - `square`: `sin(π/2 · clamp(K · tri(φ), −1, 1))`,
    `K = max(1, 1 / (2 · f · 0.010 s))`, where f = the effective rate in Hz
    (fs ÷ period while clocked). It rests at the sides and crosses between
    them as a raised-cosine glide of 10 ms, so it never clicks. (Only a
    clocked rate of 50 Hz or more gives K = 1, a crossing that fills each
    half-cycle.)
- **Cabling modes** ("cabled" = a cable exists into the jack):
  - *One jack* (either; both behave the same) carries a mono source x, placed by `law`:
    `power` `g_L = cos((p_L+1)·π/4)`, `g_R = sin((p_R+1)·π/4)`;
    `linear` `g_L = (1−p_L)/2`, `g_R = (1+p_R)/2` (L + R = x);
    `compromise` `g_L = √(cos((p_L+1)·π/4) · (1−p_L)/2)`, and likewise
    `g_R` with sin and `(1+p_R)/2`. At ±1 the far side is exactly silent.
  - *Both jacks* form a stereo pair under balance:
    `g_L = cos(max(p_L, 0)·π/2)`, `g_R = cos(max(−p_R, 0)·π/2)`. Both are at
    unity in the centre, and only the far side fades.
  - *Neither*: both outputs are silent; the LFO keeps time.
- **Free-running phase:** 0 at the module's first sample, then
  `(φ_a + (n − n_a) · rate_eff / fs) mod 1`, keyed to the module's absolute
  sample count n. It re-anchors continuously at a block start only when
  `rate_eff` changes, so a steady rate is the same at any block size and a
  `rate_cv` change steps the speed at a block boundary without a phase jump.
- **Clock lock:** edges are detected per sample, the last state carried
  across blocks, and the clock starts low.
  - The lock engages at the second edge after patching; the phase continues
    from where it was at that edge.
  - Locked: `φ[n] = ((n − anchor) / period) mod 1` with
    `period = interval × division` samples. When the measured interval
    changes, the new period starts at that edge, again with no phase jump.
  - A stopped clock keeps the last period; there is no timeout.
  - Unpatching the clock drops the lock, and the free LFO carries on from the
    locked phase at `rate_eff`.
  - **Quirk (flagged):** a `division` edit while locked takes effect only at
    an edge where the measured interval changes. Under a steady clock it is
    ignored until the clock is re-patched or its tempo changes.
- **Tremolo:** at 1 the right side reads the mirror of the swing. With
  `pan` and `pan_cv` at 0 the two gains are then equal: a mono tremolo,
  silence to unity (power law). In between, the sound swirls. Constant power
  holds only at `tremolo` 0.
- **Neutral:** a stereo pair at `pan` 0, `depth` 0 (no `pan_cv`) passes
  through bit for bit. The `power` law is the `stereo_speaker_output` sink's
  placement and keeps `g_L² + g_R² = 1`.
- Non-finite audio passes through.

## Node UI
`pan` slider (`%.2f L..R`); `depth` and `tremolo` sliders 0…1; drags for
`rate` (`%.2f Hz`), `division` (`%.2f ticks`) and `cv_depth`
(`%.2f oct/unit`); dropdowns for `shape` and for `law`, which is labelled
`law (-3/-4.5/-6 dB)`.

## Persistence
All parameters are saved. The sample count, phase anchor and clock-lock
state are runtime-only; like all engine state they survive Stop/Start
(engine chapter §6.4).

## Reconstruction notes
- Reference: phase computed from an integer sample count, never
  accumulated; the clock lock behaves exactly like `phaser`'s and `flanger`'s.
- Pinned by tests:
  - Laws: constant power at every pan; centre levels −3.0103, −4.5154 and
    −6.0206 dB; hard pan silences the far side for every law; linear sums to
    the source; either jack places identically; power equals the sink's
    formula exactly.
  - Balance: a centred stereo pair is bit-exact; balance fades only the far
    side.
  - LFO: depth 0 is static; the sine places at depth·sin; the triangle's
    corners fall at ¼ and ¾; position clamps at the wall.
  - Rate: `rate_cv` +1 is bit-exactly the knob doubled; a moving rate keeps
    the phase continuous.
  - Exactness: block-size exact at 64/128/512/1000 for every shape, both
    free-running (with `pan_cv`, `rate_cv` and tremolo) and clocked.
  - Clock: a clocked cycle is `division` clock intervals; unpatching causes
    no jump.
  - Square and tremolo: the square's steepest step is K × the sine's;
    tremolo 1 gives equal gains; tremolo 0 is bit-exact.
  - Robustness: NaN/inf CVs equal the unpatched render; `pan_cv` is per
    sample and 1:1; a voice input equals its summed render; nothing cabled
    is silent while the LFO keeps counting; absurd parameters are clamped.
