# `drift` — Drift
> Smooth wandering random CV: seeded random targets at a set rate (or on clock edges), joined by half-cosine glides.

| Property | Value |
|---|---|
| Category | Modulation |
| Reference class | `Drift` — `src/pysynthrack/modules/drift.py` |
| Reference renderer | `_render_drift` — `src/pysynthrack/audio/renderers/mod_sources.py` |
| Polyphony | Mono. Voice-buffer `rate_cv` and `clock` inputs are summed to mono (the docs say `rate_cv` is averaged; the code sums — flagged) |
| Channels | Mono |
| Latency | None |
| External resources | None |

## What it does
A fluctuating random voltage in the Buchla / Wogglebug style: filter cutoffs that
breathe, pitch that drifts like an old oscillator, pan that never sits still. At
every tick a new target is drawn, and the output travels there along a smooth
curve. `stepped` gives the targets as a stepped S&H twin, and `trig` gives a
random clock at the same pace.

## Inputs
| Port | Kind | Meaning, range & units | When unpatched |
|---|---|---|---|
| `rate_cv` | cv | Exponential rate, block mean: `rate_eff = clamp(rate · 2^(cv_depth · mean), 0.02, 50)`. The exponent is clipped to ±64; a non-finite mean reads 0. | Rate is `rate`. |
| `clock` | gate | While patched, ticks happen on its rising edges **instead of** the internal rate, and each glide is sized from the measured gap between edges. | Internal ticks at `rate_eff`. |

## Outputs
| Port | Kind | What it carries (range & units) |
|---|---|---|
| `cv` | cv | The smooth wander. Bipolar: `depth · v`, within ±`depth`. Unipolar: `depth · (v + 1)/2`, within 0…`depth`. |
| `stepped` | cv | The current target b, held from its tick on, with the same scaling as `cv`. |
| `trig` | gate | A pulse at every tick: high for min(round(0.001·fs), max(1, ⌊interval/2⌋)) samples (1 ms unless the interval is under 2 ms). It carries over block ends. |

## Parameters
| Key | Type | Default | Range / options | Unit | What it does |
|---|---|---|---|---|---|
| `mode` | enum | `"smooth"` | `"smooth"`, `"walk"` | — | How targets are drawn (Behaviour). Any other value acts as `"smooth"`. |
| `rate` | float | `0.5` | UI 0.02…50; engine clamps 0.02…50 | Hz (ticks per second) | Internal tick rate. |
| `glide` | float | `1.0` | UI 0…1; engine clamps 0…1 | fraction of the interval | Share of each interval spent travelling. 0 = stepped (`cv` equals `stepped`); 1 = one continuous curve; 0.3 arrives early and waits. |
| `step` | float | `0.25` | UI 0…1; engine clamps 0…1 | fraction of the ±1 range | `walk` only: the scale of the random step. 0 = never moves. |
| `depth` | float | `1.0` | UI 0…1; engine clamps 0…1 | linear | Output amplitude. 0 gives exact zeros on `cv` and `stepped`, but ticks, draws and `trig` continue. |
| `bipolar` | bool | `true` | `false`, `true` | — | ±`depth`, or 0…`depth`. |
| `cv_depth` | float | `1.0` | UI 0…4; engine clamps −10…10 | octaves per CV unit | Scales `rate_cv`; 0 makes it inert. |
| `seed` | int | `1` | UI 0…999999; engine reads negatives as 0 | — | All randomness. Every value, 0 included, is an ordinary deterministic seed. |

## Behaviour
- **Ticks (internal).** The first tick is at the module's first sample. After
  that, next tick = previous tick + interval, with
  interval = max(1, round(fs / `rate_eff`)) samples, re-read every block. If a
  rate increase puts the next tick in the past, it fires at the block start. At a
  constant rate every tick lands on the same absolute sample at any block size.
- **Ticks (clocked).** Each rising edge of `clock` is a tick. Until the first
  edge, the internal value is 0 (so `cv` and `stepped` show 0, or 0.5·`depth`
  when unipolar). The first edge jumps straight to its target; after that each
  glide spans `glide` × the gap since the previous edge.
- **Targets** b (internal scale ±1):
  - `smooth`: uniform in [−1, 1).
  - `walk`: previous target + `step` · N(0, 1), reflected off ±1 until it lies
    inside. The first walk starts from 0.
- **Glide.** At a tick at sample T, a new segment starts from the current value
  a (the previous sample's value; 0 at the very first tick) toward the new
  target b, over G = max(1, round(`glide` · interval)) samples:
  v[n] = a + (b − a) · ½ · (1 − cos(π · min(1, (n − T + 1)/G))).
  The tick sample is already the first step. v arrives exactly at b on sample
  T + G − 1 and holds there. A tick that lands mid-glide continues from where the
  value is, so `cv` never jumps; this includes rate changes.
- **Seed.** The targets are a pure function of the seed and the tick history, so
  output is identical run to run and at every block size. A live **seed change
  restarts the module**: the next block begins with a tick from value 0, so `cv`
  jumps to the centre and starts a new glide (flagged). In clocked mode the value
  instead sits at 0 until the next edge, which jumps straight to its target. A
  clock that is already high counts as an edge.
- `mode` and the other parameters take effect at the next block without a
  restart. A walk continues from the current target.

## Node UI
Standard controls:
- a `mode` dropdown;
- a `rate` drag labelled "rate (values/s)" (0.02…50, `%.2f Hz`);
- `glide` / `step` / `depth` sliders (0…1);
- a `bipolar` checkbox;
- a `cv_depth` drag (0…4, `oct/unit`);
- a `seed` integer drag.

## Persistence
All parameters are saved. Tick schedule, segment, targets and generator are
runtime-only. A reload reproduces the same wander.

## Reconstruction notes
- Invariants pinned by tests:
  - internal ticks are exactly round(fs/rate) apart, starting at sample 0;
  - `trig` is round(0.001·fs) wide, one pulse per tick, carried across block
    boundaries;
  - output is bit-exact at blocks of 64 vs 2048;
  - glide 0 equals `stepped`;
  - glide 1 is the half-cosine from a to b, arriving exactly;
  - clocked glides use the measured interval.
- Draws (uniform / standard normal) come from a seeded PCG64 generator; a port
  guarantees "deterministic per seed", not the reference's exact targets.
