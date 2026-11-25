# `mic_input` — Mic Input
> A live audio input device (microphone, interface) as a stereo audio source.

| Property | Value |
|---|---|
| Category | Sources |
| Reference class | `MicInput` — `src/pysynthrack/modules/micinput.py` |
| Reference renderer | `_render_mic_input` — `src/pysynthrack/audio/renderers/io.py` |
| Polyphony | Mono per channel (not voice-aware) |
| Channels | Stereo: capture channel 1 → `left`, channel 2 → `right`; a one-channel device feeds both |
| Latency | None added: the block captured in an audio cycle is output in that same cycle (only the device's own buffering applies) |
| External resources | An audio capture device; its presence switches the engine to a full-duplex audio stream |

## What it does
Brings live audio — a voice, a beatbox, an instrument — into the graph, as
sound or (via `crossover` / `audio_to_cv`) as a modulation source. Warning: if
the speakers reach the microphone the patch will howl; use headphones.

## Inputs
None.

## Outputs
| Port | Kind | What it carries (range & units) |
|---|---|---|
| `left` | audio | Capture channel 1 × `gain`, as delivered by the device (no other processing, no clipping); silence when nothing is captured. |
| `right` | audio | Capture channel 2 × `gain` (channel 1 for a one-channel device). |

## Parameters
| Key | Type | Default | Range / options | Unit | What it does |
|---|---|---|---|---|---|
| `device` | string | `""` | `""` or a capture device name | — | Input device; `""` = the system default input. |
| `gain` | float | `1.0` | UI 0…2; no engine clamp | × (linear) | Gain on both channels. |

## Behaviour
- At Start audio, if the patch contains a `mic_input`, the engine opens a
  full-duplex stream (input + output) instead of output-only. If that fails (no
  device, busy, permission denied, rate mismatch) it falls back to output-only,
  logs a console warning, and every `mic_input` renders silence; the rest of the
  patch plays.
- One capture device per patch: the first `mic_input` in patch order chooses
  the device; every `mic_input` outputs that same capture with its own `gain`.
- Device changes, and adding a first `mic_input` while audio is already
  running, take effect at the next Start (Stop/Start); live recompiles do not
  reopen the input.
- At most two capture channels are used (the device's channel count clamped to
  1…2).
- Silence when nothing has been captured (output-only stream, before the first
  capture, after Stop). A captured block shorter than the render block is
  zero-padded; a longer one is truncated.

## Node UI
`device` dropdown of capture-capable devices (names de-duplicated; listed when
the node is built; always contains `""` and the saved name) with a **Refresh**
button that re-enumerates in place (status `Refreshed audio input devices: N
found`); `gain` slider 0…2.

## Persistence
Both parameters are saved (`device` by name). Captured audio is runtime-only.

## Reconstruction notes
- Invariants pinned by tests: a two-channel block maps to left/right; a
  one-channel block feeds both; gain scales both; no captured block → silence;
  short block zero-padded, long block truncated; Stop discards the captured
  block.
