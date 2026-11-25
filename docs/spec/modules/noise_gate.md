# `noise_gate` — Noise Gate
> Downward gate with Schmitt hysteresis, hold timer, attack/release ramps, a range floor, external sidechain and a 0/1 `open` output.

| Property | Value |
|---|---|
| Category | Effects |
| Reference class | `NoiseGate` — `src/pysynthrack/modules/noise_gate.py` |
| Reference renderer | `_render_noise_gate` — `src/pysynthrack/audio/renderers/dynamics.py` |
| Polyphony | Voice-aware on `in` (layout-deciding): each row has its own detector, open/closed state, hold timer and gain; `open` is per row. `sidechain` with a voice-buffer `in`: unpatched → each row keys off its own `in` row; mono or 1-row → shared by every row; same row count → row by row; any other row count → the mean of its rows, shared. With a mono `in`, a voice-buffer `sidechain` is summed |
| Channels | Mono |
| Latency | None (no lookahead: the opening ramp starts on the sample the level crosses the threshold) |
| External resources | None |

## What it does
Turns the quiet parts down. While the key's level is above `threshold` the
gate is open and the signal passes untouched; when the level falls away it
closes and pulls the output down to the `range` floor (a full mute, or a
gentle expander-style duck). Hysteresis and hold stop it chattering on
borderline or briefly dipping signals; `attack` and `release` shape the edges.
`open` is a clean 0/1 gate of the decision, so any audio can drive an
envelope, a VCA or a clock reset (a crude beat detector).

## Inputs
| Port | Kind | Meaning, range & units | When unpatched |
|---|---|---|---|
| `in` | audio | Signal to gate. | Both outputs are silence (`open` = 0); the gate state is held. |
| `sidechain` | audio | External key: the gate opens and closes on this but still gates `in`. | Normalled to `in` (ordinary gate). |

## Outputs
| Port | Kind | What it carries (range & units) |
|---|---|---|
| `out` | audio | `in` × the gate gain (ramping between 1 when open and the floor when closed). Same layout as `in`. |
| `open` | cv | Exactly 1.0 on samples where the gate is open, 0.0 where it is closed (the decision, not the ramp). Same layout as `in`. |

## Parameters
| Key | Type | Default | Range / options | Unit | What it does |
|---|---|---|---|---|---|
| `threshold` | float | `-45.0` | UI −80…0; at or below −80 the gate is bypassed | dBFS | Open level. At ≤ −80: always open, `out` = `in` bit-exact, `open` = 1. |
| `hysteresis` | float | `4.0` | UI 0…24; engine treats < 0 as 0 | dB | The gate closes only below `threshold − hysteresis` (anti-chatter gap). |
| `attack` | float | `1.0` | UI 0.1…50; ≤ 0 = instant | ms | Time constant of the opening ramp. |
| `hold` | float | `40.0` | UI 0…500; engine treats < 0 as 0 | ms | How long the level must stay below the close threshold before the gate closes. |
| `release` | float | `150.0` | UI 5…2000; ≤ 0 = instant | ms | Time constant of the closing ramp. |
| `range` | float | `-80.0` | UI −80…0; at or below −80 = full mute | dB | Closed-gate gain 10^(range/20); at ≤ −80 exactly 0. A higher value only ducks. |

## Behaviour
- **Detector:** a peak follower on |key|: it jumps at once to any higher
  sample, otherwise decays toward the current one with a 10 ms one-pole. Level
  = 20·log10(max(follower, 1e-9)) dBFS.
- **Decision**, per sample: the gate opens on any sample whose level is above
  `threshold` (strictly). While open, a sample whose level is below
  `threshold − hysteresis` (strictly) is "quiet"; the gate closes on the H-th
  consecutive quiet sample, H = max(1, round(`hold` · fs / 1000)), and any
  non-quiet sample re-arms the full hold. Between the two thresholds the gate
  keeps its state, so a level parked at the boundary cannot chatter.
- **Gain:** each sample `g += c · (target − g)`, target 1 when open or the
  floor when closed, `c = 1 − exp(−1 / (τ · fs))` with τ = `attack` while g
  rises and `release` while it falls. Once open and settled, `out` equals `in`.
- Power-up: closed, with the gain at the floor, so the first onset ramps in
  at the attack rate.
- **Bypass:** `threshold` ≤ −80 short-circuits as above and pauses the gate
  (detector, state and gain resume from their old values when it is raised).
- Parameters are read once per block (a `range` move retargets the ramp). A
  change of `in` row count resets every row to closed.
- A NaN/inf sample in the key yields at most that one non-finite output
  sample, but the detector then stays NaN: the gate freezes open or closed,
  whichever it was, until a reset (flagged).
- Block-size independent and bit-exact at any block size.

## Node UI
Standard controls only: sliders for `threshold` (−80…0 dBFS), `hysteresis`
(0…24 dB) and `range` (−80…0 dB); drag fields for `attack` (0.1–50 ms), `hold`
(0–500 ms) and `release` (5–2000 ms). `open` carries the standard CV meter
bar.

## Persistence
All six parameters are saved. Detector, gate state, hold timer and gain are
runtime-only.

## Reconstruction notes
- Reference: instant-attack peak follower → Schmitt trigger with a hold
  counter → asymmetric one-pole on the linear gain, all per sample.
- Invariants pinned by tests: `threshold` −80 is bit-exact with `open` = 1;
  silence stays silence; a loud tone passes at unity once open; `range` −80
  mutes to < 1e-4 and `range` −12 ducks to 0.251× (within 5 %); a 40 Hz sine
  at the threshold chatters without hysteresis (> 20 transitions) and holds
  steady with 12 dB of it or with a 60 ms hold; a 300 ms hold closes 300 ms
  later than no hold (within 5 %); `open` is strictly 0/1 and matches the
  audible gating; blocks are bit-exact across sizes; one voice row equals
  mono.
