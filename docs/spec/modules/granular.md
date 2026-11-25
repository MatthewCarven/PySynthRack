# `granular` — Granular
> Grain cloud over a live-recorded history buffer: grain delay, granular pitch shift, scatter sprays, freeze and scrub.

| Property | Value |
|---|---|
| Category | Effects |
| Reference class | `Granular` — `src/pysynthrack/modules/granular.py` |
| Reference renderer | `_render_granular` — `src/pysynthrack/audio/renderers/pitch_time.py` |
| Polyphony | Mono. A voice-buffer `in` is summed into one buffer; a voice-buffer `position_cv` is averaged over its rows (idle rows included); a voice-buffer `freeze` gate is summed (any row high freezes). All outputs are mono |
| Channels | Mono in; `out` hears every grain centred; `out_l` / `out_r` are a per-grain stereo scatter of the same cloud |
| Latency | 2 samples on the wet (at `position` 0, `pitch` ≤ 0) and on the dry, which is delayed to match; the wet also reads `position · buffer` into the past |
| External resources | None |

## What it does
The input is recorded continuously into a ring `buffer` seconds long. A
scheduler fires grains — short windowed reads of that history, each played
at its own rate — `density` times a second, `size` ms long, from `position`
of the buffer back, transposed by `pitch`; the output is every grain in
flight, summed. At the defaults (hann grains at 50 % overlap, pitch 0) the
grains tile to exactly one: a 2-sample delay you then bend. `pitch` gives the
classic, audibly grainy pitch shift; low `density` stutters; the sprays turn
the stream into a cloud; `freeze` holds the buffer and `position` /
`position_cv` scrub it.

## Inputs
| Port | Kind | Meaning, range & units | When unpatched |
|---|---|---|---|
| `in` | audio | Signal recorded into the buffer. | All three outputs are silent and the module pauses: its clock, buffer and grains in flight are kept as they were. |
| `position_cv` | cv | Adds to the read point: `p = clamp(position + spray + position_cv_depth · cv, 0, 1)`, using the CV sample at each grain's onset, latched for that grain. A NaN sample reads as position 0. | No offset. |
| `freeze` | gate | High (> 0.5) stops recording on that exact sample; ORed with the `freeze` parameter. | Only the parameter freezes. |

## Outputs
| Port | Kind | What it carries (range & units) |
|---|---|---|
| `out` | audio | Every grain at unity gain, unpanned, blended with the dry by `mix`. |
| `out_l` | audio | The cloud with each grain at its left pan gain, blended with the (centred) dry. Bit-identical to `out` while `width` = 0. |
| `out_r` | audio | The same with each grain's right pan gain. |

## Parameters
| Key | Type | Default | Range / options | Unit | What it does |
|---|---|---|---|---|---|
| `buffer` | float | `2.0` | UI 0.5…10; engine clamps 0.5…10 | s | History length B = round(buffer · fs) samples. A change keeps the history that fits but drops the grains in flight and restarts the scheduler (below). |
| `density` | float | `25.0` | UI 0.5…100; engine clamps 0.5…100 | grains/s | Mean grain rate; nominal hop = fs / density samples (fractional, carried exactly). |
| `spray_time` | float | `0.0` | UI 0…1; engine clamps 0…1 | — | Onset jitter: each interval = hop · (1 + spray_time · (2u₀ − 1)). 0 synchronous, 1 fully asynchronous (0…2 hops, same mean). |
| `size` | float | `80.0` | UI 10…500; engine clamps 10…500 | ms | Grain length L = max(16, round(size · fs / 1000)) samples, rounded up to even. |
| `pitch` | float | `0.0` | UI −24…24; engine clamps −24…24 | st | Per-grain transposition; grain read rate = 2^(st/12). |
| `spray_pitch` | float | `0.0` | UI 0…1200; engine clamps 0…1200 | cents | Transposition scatter: st = pitch + (spray_pitch / 100) · (2u₂ − 1), total clamped to ±36 st. |
| `position` | float | `0.0` | UI 0…1; engine clamps 0…1 | fraction of `buffer` | How far back grains read: 0 = now, 1 = `buffer` seconds ago (frozen: 0 = last recorded sample, 1 = oldest). |
| `spray_pos` | float | `0.0` | UI 0…1; engine clamps 0…1 | fraction of `buffer` | Read-point scatter: p = position + spray_pos · (2u₁ − 1), then the CV, then clamp 0…1. |
| `position_cv_depth` | float | `1.0` | UI −1…1; engine clamps −1…1 | buffer fractions per CV unit | Scales `position_cv`; 1 = a 0…1 CV sweeps the whole buffer; negative inverts. |
| `window` | enum | `"hann"` | `"hann"`, `"triangle"`, `"expo"` | — | Grain envelope (Behaviour). Any other value acts as `"hann"`. |
| `width` | float | `0.0` | UI 0…1; engine clamps 0…1 | — | Stereo scatter: pan = width · (2u₃ − 1); gains L = min(1, 1 − pan), R = min(1, 1 + pan) (constant-peak: a centred grain is unity in both). |
| `freeze` | bool | `false` | `false`, `true` | — | Hold the buffer: stop recording, keep reading. ORed with the gate. |
| `mix` | float | `1.0` | UI 0…1; engine clamps 0…1 | — | out = (1 − mix) · dry + mix · wet; dry = live input delayed 2 samples, centred in all three outputs, still live while frozen. |
| `seed` | int | `1` | UI 0…999999; must be ≥ 0 — a negative value raises an error once any spray or `width` is on (flagged) | — | Seeds the per-grain random draws: same seed + same input → the same cloud. |

## Behaviour
- **Scheduler.** The first grain fires on the first rendered sample; grain i+1
  fires at t + interval, onset sample = ⌊t⌋. If a `density` / `spray_time`
  change makes the next onset already past, that grain fires at once.
- **Latched grains.** A grain's onset, read point, rate, length, window, level
  and pan are fixed when it fires; any knob change reaches the next grain
  only (no zipper, no clicks).
- **Read point.** A grain starts reading D = max(h, p · B) samples behind the
  newest recorded sample, with head start h = 2 + ⌈a · (L − 1)⌉, a =
  max(0, rate − 1) while recording, a = rate while frozen — so a fast grain
  never overtakes the recording. If h > B the grain is shortened to
  L = max(16, ⌊(B − 2) / a⌋ + 1), rounded up to even.
- **Reads** are interpolated (exact at whole-sample positions) and never pass
  the newest recorded sample minus 2: a grain running beside the record
  point when a freeze lands holds its last value instead of reading stale data.
- **Windows** (k = 0…L−1): hann 0.5 − 0.5 · cos(2πk/L) (periodic);
  triangle 1 − |2k/L − 1|; expo a linear rise k/a over a = max(1,
  round(0.1 · L)) samples, then exp(ln(0.001) · (k − a) / max(1, L − 1 − a))
  (−60 dB at the end).
- **Level.** Each grain × 1 / max(1, density · L₀ / fs · m), L₀ = the nominal
  (unshortened) grain length, m = the window's mean over L₀ (exactly 0.5 for
  hann and triangle). A dense cloud sits at the input
  level (DC through a dense hann/triangle cloud is exactly 1.0); sparse
  grains play at their natural level.
- **Cap.** At most 96 grains in flight; grains due beyond that are skipped
  (the schedule carries on).
- **Randomness.** Grain i draws four uniforms u₀…u₃ ∈ [0, 1) from a stream
  keyed by (seed, i), so the cloud is independent of block size. While every
  spray and `width` is 0, no draws are made.
- **Freeze.** Per sample, frozen = gate > 0.5 or the parameter. Recording
  stops; the buffer runs on recorded time, so on release recording resumes
  seamlessly (no hole, no repeat). Frozen from an empty buffer is silence.
- **Rebuild.** Changing `buffer` (or the sample rate or block size) keeps
  the history that fits, drops the grains in flight (about one grain of
  dropout) and restarts the scheduler: the next grain fires at once and the
  random stream restarts from grain 0.
- **Exact neutral.** At the defaults, out[n] = in[n − 2] bit-exact once the
  first grain has faded in (the first grain fades in over half a grain).
  `position` 0.25 of a 2 s buffer is exactly a 22050-sample delay at 44.1 kHz.
  `mix` 0 gives the 2-sample-delayed dry on all three outputs exactly.
- Bit-exact at any block size, sprays, freeze edges and CV included.

## Node UI
Standard controls: a combo for `window`; drags for `buffer` (0.5–10 s,
labelled "history"), `density` (0.5–100 /s), `size` (10–500 ms),
`spray_pitch` (0–1200 ct) and `seed` (0–999999); sliders for `pitch`
(±24 st), `position` ("now < > past"), `spray_time` ("sync < > async"),
`spray_pos`, `width` ("L/R scatter"), `mix` and `position_cv_depth`
(−1…1, "buffer/unit"); a checkbox labelled "freeze (or gate)".

## Persistence
All 14 parameters are saved. The buffer, grains in flight, scheduler and
random position are runtime-only.

## Reconstruction notes
- Reference: 4-point cubic Hermite (Catmull-Rom) reads, exact at whole-sample
  positions (hence the bit-exact neutral); the uniforms come from a PCG64
  generator keyed by (seed, grain index), so a bit-identical cloud needs it.
- Invariants pinned by tests: defaults = 2-sample delay; `position` delay
  exact; `mix` 0 exact; pitch exact inside a grain; grains/s counted on DC;
  dense hann/triangle clouds = 1.0 on DC; constant-peak pan; `out` unchanged
  by `width`; recorded time continuous across a freeze; constant CV equals
  the same static `position`; a voice-buffer CV is averaged; CV pins at the
  buffer ends; block-size independence.
