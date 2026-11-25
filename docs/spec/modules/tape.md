# `tape` — Tape
> Analog tape character in one pass — wow, flutter, drift, saturation, hiss, head bump — plus a tape-stop gate.

| Property | Value |
|---|---|
| Category | Effects |
| Reference class | `Tape` — `src/pysynthrack/modules/tape.py` |
| Reference renderer | `_render_tape` — `src/pysynthrack/audio/renderers/pitch_time.py` |
| Polyphony | Voice-aware: each row of `in` (and of `in_r`) has its own delay line, saturation and shelf memory and dry path; the modulation, the stop transport and the hiss are shared — the same hiss samples go into every row, idle rows included (flagged). `in` and `in_r` may carry different layouts; each side keeps its own. A voice-buffer `stop` gate is summed (any row high stops) |
| Channels | Mono; stereo while `in_r` is cabled: one transport for both tracks, each track with its own line, saturation, shelf and hiss |
| Latency | 0 when neutral (every flavour off) or when `mix` = 0; otherwise round(0.010 · fs) samples (441 at 44.1 kHz), +16 samples while `sat` > 0. The dry is delayed to match. After a tape-stop the wet also trails the dry (Behaviour) |
| External resources | None |

## What it does
Stamps an analog tape machine's character onto a signal. Wow, flutter and
drift modulate a short (~10 ms) delay — a moving delay is a moving pitch —
then come saturation, a hiss floor and a 60 Hz head-bump shelf, blended with
the latency-matched dry: `in → modulated delay → (× speed) → saturation →
+ hiss → bump shelf → mix`. A fresh tape is transparent until a knob is
turned. The `stop` gate coasts the tape to a halt and spins it back up.

## Inputs
| Port | Kind | Meaning, range & units | When unpatched |
|---|---|---|---|
| `in` | audio | Signal to tape; the left track in stereo mode. | Mono: silence. Stereo (`in_r` cabled): `out` is silent and the left track gets no hiss. |
| `in_r` | audio | Right track. A cable here selects stereo mode, even if its source is silent. | Mono tape; `out_r` carries no buffer (downstream reads it as unpatched). |
| `stop` | gate | Tape-stop: a rising edge coasts the head to a halt over `stop_time`; a falling edge spins it up over `start_time`. | Never stops (bit-exact with a tape that has no stop). |

## Outputs
| Port | Kind | What it carries (range & units) |
|---|---|---|
| `out` | audio | The taped signal blended with the dry; `in`'s layout. |
| `out_r` | audio | The right track (stereo mode only); `in_r`'s layout. |

## Parameters
| Key | Type | Default | Range / options | Unit | What it does |
|---|---|---|---|---|---|
| `wow` | float | `0.0` | UI 0…1; engine clamps 0…1 | depth | Slow sway: delay swing ±2.5 ms · wow, a 1 Hz sine (≈ ±27 cents peak at 1). |
| `flutter` | float | `0.0` | UI 0…1; engine clamps 0…1 | depth | Fast waver: delay swing 0.5 ms · flutter · (0.65 · 9 Hz sine + 0.35 · noise low-passed at 18 Hz, unit variance). |
| `drift` | float | `0.0` | UI 0…1; engine clamps 0…1 | depth | Random speed wander: delay swing 3 ms · drift · clamp(noise low-passed at 0.35 Hz, unit variance, ±1). |
| `sat` | float | `0.0` | UI 0…1; engine clamps 0…1 | drive | y = tanh(d · x) / tanh(d), d = 6 · sat, run at 4× oversampling: ±1 stays ±1, small signals gain d / tanh(d) (×6, +15.6 dB, at 1). |
| `hiss` | float | `-80.0` | UI −80…−30; ≤ −80 = off; engine caps at −30 | dBFS RMS | Gaussian white noise of RMS 10^(hiss/20), added after saturation (so the bump colours it); in the wet path, so scaled by `mix`. |
| `bump` | float | `0.0` | UI 0…6; engine clamps 0…6 | dB | Low-shelf boost, 60 Hz corner, shelf slope 1. |
| `mix` | float | `1.0` | UI 0…1; engine clamps 0…1 | — | out = (1 − mix) · dry + mix · wet. 0 returns the input undelayed, bit-exact. |
| `stop_time` | float | `1.0` | UI 0.05…8; engine clamps 0.05…8 | s | Coast-down: speed 1 → 0, linear in speed. |
| `start_time` | float | `0.5` | UI 0.05…8; engine clamps 0.05…8 | s | Spin-up: speed 0 → 1, linear in speed. |

## Behaviour
- **Read delay** per sample: 10 ms + the wow/flutter/drift sum, at least 2
  samples, linearly interpolated. The wow/flutter sines count samples since
  the tape (re)started; the noise streams are deterministic per module
  instance (seeded from its id). Everything is block-size independent.
- **Exact neutrals.** `wow` = `flutter` = `drift` = `sat` = `bump` = 0 and
  `hiss` ≤ −80 → output = input, bit-exact, undelayed. `mix` = 0 → input,
  bit-exact, undelayed, whatever else is set — so moving `mix` off 0 (or
  leaving neutral) shifts the dry by the 10 ms latency (flagged).
- **Tape-stop.** Edges per sample (gate > 0.5). env rises 0 → 1 linearly over
  round(stop_time · fs) samples from a rising edge and falls back over
  round(start_time · fs) from a falling edge; an edge mid-ramp continues from
  the current level. Speed = 1 − env multiplies the wet (signal and hiss):
  exact silence when stopped, click-free fades.
- **Lag.** The read point trails live by the running sum of env (the pitch
  dive and climb). A falling edge that finds the head fully stopped resets the
  lag to 0 (inaudible: the head is silent), so after a full stop + start the
  wet runs (round(start_time · fs) − 1)/2 samples (≈ start_time/2) behind the
  dry until the next stop — a doubling when `mix` < 1. Partial stops keep and
  accumulate lag, capped at ⌈(stop samples + start samples)/2⌉.
- With `stop` patched and neutral settings the output is the input, bit-exact,
  until the first stop. While `mix` = 0 the transport idles.
- The shelf's memory resets whenever `bump` changes (may click while dragged).
- **Restart from rest** (delay line and dry path emptied — about 10 ms of
  silence when not neutral — modulation clock, noise streams and transport
  reset): first leaving neutral; `sat` crossing between 0 and > 0;
  cabling or uncabling `in_r` or `stop`; raising `stop_time` / `start_time`
  above their running maximum while `stop` is cabled; a change of row
  layout, block size or sample rate.
- After a neutral or `mix` = 0 spell, re-engaging first replays the ~10 ms
  that was in the line when it went quiet (flagged).
- Stereo: the same signal on both tracks with `hiss` off gives two outputs
  identical to the mono tape's, bit for bit, stop included.

## Node UI
Standard controls: sliders for `wow`, `flutter`, `drift`, `sat` and `mix`
(0–1), `hiss` (−80…−30 dB) and `bump` (0–6 dB); drags for `stop_time` and
`start_time` (0.05–8 s).

## Persistence
All parameters are saved. Delay lines, noise generators, the modulation
clock and the stop transport are runtime-only.

## Reconstruction notes
- Reference: linear-interpolated modulated delay; 4× oversampled tanh
  (linear-phase filters, the 16-sample latency); RBJ low shelf; seeded
  Gaussian noise through one-pole low-passes.
- Invariants pinned by tests: neutral and `mix` 0 bit-exact; block-size
  independence with every flavour on; one row ≡ mono; hiss RMS within 10 %
  of 10^(dB/20); `bump` lifts 30–90 Hz and leaves 2–8 kHz within 0.5 dB;
  THD rises with `sat`; `wow` 1 ≈ 30 Hz peak deviation on 2 kHz; stop: linear
  pitch dive, silence while stopped, lag (start samples − 1)/2 after each full
  cycle, never accumulating; a cabled gate that never rises ≡ unpatched;
  stereo same-signal ≡ mono.
