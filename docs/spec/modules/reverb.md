# `reverb` — Reverb
> Stereo feedback-delay-network reverb: mono in, decorrelated L/R tail, decay/damping/mix CV and a lossless freeze.

| Property | Value |
|---|---|
| Category | Effects |
| Reference class | `Reverb` — `src/pysynthrack/modules/reverb.py` |
| Reference renderer | `_render_reverb` — `src/pysynthrack/audio/renderers/reverb_delay.py` |
| Polyphony | Mono. A voice-buffer `in` is summed; voice-buffer CVs are summed over their rows, then block-averaged; a voice-buffer `freeze` gate is summed (any row high freezes) |
| Channels | Mono in → stereo out: two decorrelated wet taps; the dry is centred |
| Latency | None on the dry. The tail starts after the shortest line: 1103 · (0.25 + 0.75 · size) samples at 44.1 kHz (≈ 6–25 ms) |
| External resources | None |

## What it does
Turns a mono sound into a sense of space. The input is diffused and fed
through eight cross-coupled delay lines that bloom into a dense, decaying
wash; two different combinations of the lines give a wide stereo tail.
`size` sets the room, `decay` the tail length, `damping` how quickly the
highs die, `mix` the balance. Hold `freeze` and whatever is ringing hangs
as a pad you can play over.

## Inputs
| Port | Kind | Meaning, range & units | When unpatched |
|---|---|---|---|
| `in` | audio | Signal to reverberate. | Both outputs silent; the tank is kept. |
| `decay_cv` | cv | `decay_eff = clamp(decay + cv_depth · cv, 0, 1)`, cv = the block mean (non-finite → 0). | `decay` exactly. |
| `damping_cv` | cv | `damping_eff = clamp(damping + cv_depth · cv, 0, 1)`, block mean. | `damping` exactly. |
| `mix_cv` | cv | `mix_eff = clamp(mix + cv_depth · cv, 0, 1)`, block mean. | `mix` exactly. |
| `freeze` | gate | High (> 0.5) holds the tail (Behaviour); ORed with the `freeze` parameter. | Only the parameter freezes. |

## Outputs
| Port | Kind | What it carries (range & units) |
|---|---|---|
| `out_l` | audio | (1 − mix) · in + mix · wet_L. |
| `out_r` | audio | (1 − mix) · in + mix · wet_R (decorrelated from wet_L). |

## Parameters
| Key | Type | Default | Range / options | Unit | What it does |
|---|---|---|---|---|---|
| `size` | float | `0.5` | UI 0…1; engine clamps 0…1 | — | Scales every line length by 0.25 + 0.75 · size (small room → hall). No CV; moving it while a tail rings jumps the line lengths (audible). |
| `decay` | float | `0.5` | UI 0…1; engine clamps 0…1 after CV | — | RT60 = 0.2 · 60^decay s (0.2…12 s; ≈ 1.55 s at 0.5). Each line's loop gain = 10^(−3 · length / (RT60 · fs)), at most 0.9995. |
| `damping` | float | `0.5` | UI 0…1; engine clamps 0…1 after CV | — | One-pole low-pass in the loop at 18000 · (1/18)^damping Hz (18 kHz…1 kHz; ≈ 4.2 kHz at 0.5). |
| `mix` | float | `0.3` | UI 0…1; engine clamps 0…1 after CV | — | Dry/wet; 0 = both outputs equal the input exactly. |
| `cv_depth` | float | `1.0` | UI 0…2; not clamped | level units per CV unit | Shared scale for all three CVs; 0 disables them. |
| `freeze` | bool | `false` | `false`, `true` | — | Panel hold, ORed with the gate. Ticking acts as a rising edge at the first sample of the block it is seen in; clearing acts as a fall. |

## Behaviour
- **Network.** The input is diffused, then circulates through eight
  cross-coupled delay lines of 25…60 ms × the `size` factor (never under 32
  samples; all times scale with fs), each pass scaled by its `decay` loop
  gain and darkened by `damping`. wet_L and wet_R are two orthogonal mixes of
  the lines, at roughly the dry's level and decorrelated.
- Knobs and CVs are read once per block; `decay` / `damping` changes take
  effect at the next block without resetting the tank.
- **Freeze.** A per-sample envelope f ramps linearly 0 → 1 over
  round(0.010 · fs) samples from a rising edge and back from a fall (an edge
  mid-ramp continues from the current level). Each sample blends: damped →
  raw loop signal, every line gain → exactly 1, input into the tank → muted.
  Fully held, the tail rings unchanged for as long as the gate is high (the
  loop is lossless: neither decays nor grows); notes played meanwhile are
  heard dry only and never enter the tank. On release `decay` and `damping`
  resume and the tail decays.
- Unpatched and un-ticked, freeze has no effect at all (bit-exact with a
  reverb that has no freeze). Bit-exact at any block size.
- Exact neutral: `mix` 0 (set directly or reached via `mix_cv`) → both
  outputs equal the input.
- A sample-rate change clears the tank.

## Node UI
Standard controls: sliders for `size`, `decay`, `damping` and `mix` (0–1); a
drag for `cv_depth` (0–2, "lvl/unit"); a checkbox labelled "freeze (or gate)".

## Persistence
All parameters are saved. The tank, diffusers, damping memory and freeze
ramp are runtime-only.

## Reconstruction notes
- Reference: 8-line FDN (1103, 1321, 1543, 1759, 1987, 2203, 2423, 2647
  samples at 44.1 kHz) with an orthonormal Sylvester-Hadamard feedback matrix,
  fed by four series Schroeder allpasses (113, 167, 251, 337 samples, g 0.6);
  outputs = Hadamard rows 1 and 2 × 0.30/√8; no tail modulation, so pure
  sustained tones can ring slightly.
- Invariants pinned by tests: `mix` 0 exact; an impulse decays; more `decay`
  = longer tail; `damping` darkens it; block-size independence (512, 4096, an
  odd size); L/R decorrelated; a voice-buffer `in` summed; a constant CV ≡ the
  same static knob; `cv_depth` 0 disables; over-range CV clamps; a frozen
  tail holds within 3 dB over 10 s with the circulating energy within
  0.01 dB; a cabled freeze gate that stays low ≡ unpatched; the tick ≡ a gate
  rising at the block start.
