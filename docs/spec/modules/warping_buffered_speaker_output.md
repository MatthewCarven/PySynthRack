# `warping_buffered_speaker_output` — Warping Buffered Speaker Output
> The buffered device sink whose ring governor bends pitch on purpose: a starving ring becomes tape-style wow.

| Property | Value |
|---|---|
| Category | Outputs |
| Reference class | `WarpingBufferedSpeakerOutput` — `src/pysynthrack/modules/output.py` |
| Reference renderer | none of its own — drained by the engine's speaker pass (`src/pysynthrack/audio/numpy_backend.py`) |
| Polyphony | As `buffered_specific_speaker_output` |
| Channels | As `buffered_specific_speaker_output` |
| Latency | Default device: none. Named device: the ring's queued audio, opening at `buffers/2 × buffer_size` samples; the varispeed actuator itself adds no delay and no warm-up |
| External resources | As `buffered_specific_speaker_output` |

## What it does
`buffered_specific_speaker_output` with the opposite actuator: the governor's
correction is a plain varispeed, so it is heard. When the ring runs low the
ratio rises, the sink pushes more samples and plays them slower — the pitch
dives like a tape deck running out of juice; as the ring recovers the ratio
falls back through 1 and the pitch winds up again. An underrun becomes a
musical wow instead of a click. `auto_govern` is on by default, so picking a
device is enough. The ratio moves at a constant rate set by `brake_time` and
`spinup_time` (around 10 s each gives a slow, gentle drift).

## Inputs
| Port | Kind | Meaning, range & units | When unpatched |
|---|---|---|---|
| `in_l` | audio | As `stereo_speaker_output` (left / only source). | As `stereo_speaker_output`. |
| `in_r` | audio | As `stereo_speaker_output` (cabling selects stereo mode). | As `stereo_speaker_output` (mono mode). |
| `pan_cv` | cv | As `stereo_speaker_output`, per sample. | Pan is exactly `clamp(pan, −1, 1)`. |
| `width_cv` | cv | As `stereo_speaker_output`, per sample, stereo mode only. | Width is exactly `clamp(width, 0, 2)`. |
| `ratio_cv` | cv | As `buffered_specific_speaker_output` (target `1 + ratio_depth · mean cv`, clamped 0.5…2, overrides `auto_govern`); here the ratio also scales pitch by `1/ratio`. | `auto_govern` (default on) runs the built-in controller; off → ungoverned, push exactly the rendered block. |

## Outputs
| Port | Kind | What it carries (range & units) |
|---|---|---|
| `fill` | cv | As `buffered_specific_speaker_output`: ring fill 0…1, one block old, device-period averaged; `0.5` with no open stream; never imposes render order. |

## Parameters
| Key | Type | Default | Range / options | Unit | What it does |
|---|---|---|---|---|---|
| `gain` | float | `1.0` | UI 0…2; engine does not clamp | × (linear) | As `stereo_speaker_output`. |
| `pan` | float | `0.0` | UI −1…1; engine clamps −1…1 | position | As `stereo_speaker_output`. |
| `width` | float | `1.0` | UI 0…2; engine clamps 0…2 | × side level | As `stereo_speaker_output`. |
| `cv_depth` | float | `1.0` | UI 0…2; engine does not clamp | knob units per CV unit | As `stereo_speaker_output`. |
| `device` | string | `""` | As `specific_stereo_speaker_output` | — | Target device. `""` = master bus: an ordinary stereo speaker, no warping. |
| `buffer_size` | int | `512` | As `buffered_specific_speaker_output` | samples | As `buffered_specific_speaker_output`. |
| `device_block` | enum | `"auto"` | As `buffered_specific_speaker_output` | samples | As `buffered_specific_speaker_output`. |
| `buffers` | int | `8` | As `buffered_specific_speaker_output` | blocks | As `buffered_specific_speaker_output`. |
| `ratio_depth` | float | `0.25` | UI 0…1; engine does not clamp | ratio per CV unit | As `buffered_specific_speaker_output`. |
| `auto_govern` | bool | `true` | `true` / `false` | — | Built-in governor (target `1 + 0.5 · (0.5 − fill)`), **on by default**. Engages only once routed to a named device. |
| `brake_time` | float | `0.5` | UI 0…30; engine: ≤ 0 means instant | s | Seconds a full 0.5 → 2 rise of the ratio would take: how slowly the pitch coasts down when the ring starves. 0 = snap. |
| `spinup_time` | float | `0.25` | UI 0…30; engine: ≤ 0 means instant | s | Seconds a full 2 → 0.5 fall would take: how fast the pitch winds back up as the ring recovers. |

## Behaviour
- Everything not stated here is exactly `buffered_specific_speaker_output`
  (routing, stream sharing, half-primed ring, fallback, live changes, `fill`
  averaging, readout, Stop resets).
- **Actuator:** each governed block of `frames` samples is resampled to
  `round(frames · ratio)` samples (at least 1) with no pitch correction, so
  pitch and speed scale by `1/ratio` — ratio 1.25 plays a 1 kHz tone at
  800 Hz. When the length rounds to `frames` the block is pushed unchanged.
  No warm-up, no added latency, nothing held between blocks.
- **Slew (replaces the one-pole smoothing):** once per block the ratio moves
  toward the target by at most `1.5 · B / (t · sample_rate)`, where B is the
  engine's block size and t is `brake_time` while the ratio rises,
  `spinup_time` while it falls; a move smaller than that lands exactly. The
  glide is linear in ratio (equal steps), and a full-scale swing takes t
  seconds. It starts from 1.0 when governing begins.
- **Reach:** auto-govern targets stay within 0.75…1.25 (pitch about −3.9 to
  +5 st); a patched `ratio_cv` can reach 0.5…2 (±1 octave).

## Node UI
As `buffered_specific_speaker_output` (controls, device dropdown + Refresh,
ring readout, status-bar messages), plus drag fields for `brake_time` and
`spinup_time` (0…30 s).

## Persistence
All twelve parameters are saved. Ring contents, counters, swing and the
current ratio are runtime-only.

## Reconstruction notes
- Reference actuator: each block is resampled independently by linear
  interpolation (no state carried between blocks).
- Invariants pinned by tests: member of the stereo, routed and buffered
  families; carries its own `buffer_size`; `fill` is seeded 0.5 with no
  stream; `auto_govern` defaults on; a near-empty ring lengthens the push, a
  near-full one shortens it; auto off and no cable pushes exactly `frames`
  with no governor state; a converged 1.25 ratio puts a 1 kHz sine at
  800 Hz (the buffered sibling keeps 1 kHz); rising uses `brake_time`,
  falling `spinup_time`, recovery faster by default; a small move lands in
  one block; time 0 snaps; successive steps are equal.
