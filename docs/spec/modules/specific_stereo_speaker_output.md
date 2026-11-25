# `specific_stereo_speaker_output` — Specific Stereo Speaker Output
> A `stereo_speaker_output` that can be pinned to a chosen playback device instead of the main output.

| Property | Value |
|---|---|
| Category | Outputs |
| Reference class | `SpecificStereoSpeakerOutput` — `src/pysynthrack/modules/output.py` |
| Reference renderer | none of its own — drained by the engine's speaker pass (`src/pysynthrack/audio/numpy_backend.py`) |
| Polyphony | As `stereo_speaker_output`: audio inputs summed over their slots, `pan_cv` / `width_cv` averaged over their slots |
| Channels | Stereo out; mono / stereo modes exactly as `stereo_speaker_output` |
| Latency | Default device: none. Named device: whatever is queued in the hand-off ring (it starts empty — half full if a buffered-family sink shares the stream; typically about one block, up to its 8-block ceiling as the two clocks drift); not compensated, and not sample-synchronised with the main output |
| External resources | Default: the main output (master bus). Named device: that device's own stereo output stream, shared with other routed sinks that resolve to the same stream |

## What it does
Everything `stereo_speaker_output` does — same jacks, same pan / width / gain
/ `cv_depth` behaviour — plus `device`, the physical output it plays out of.
Typical use: a cue or headphone bus pinned to headphones while the main mix
stays on the monitors. With `device` empty it is indistinguishable from
`stereo_speaker_output`.

## Inputs
| Port | Kind | Meaning, range & units | When unpatched |
|---|---|---|---|
| `in_l` | audio | As `stereo_speaker_output` (left / only source). | As `stereo_speaker_output`. |
| `in_r` | audio | As `stereo_speaker_output` (cabling selects stereo mode). | As `stereo_speaker_output` (mono mode). |
| `pan_cv` | cv | As `stereo_speaker_output`: `p = clamp(pan + cv_depth · cv, −1, 1)`, per sample. | Pan is exactly `clamp(pan, −1, 1)`. |
| `width_cv` | cv | As `stereo_speaker_output`: width modulation, per sample, stereo mode only. | Width is exactly `clamp(width, 0, 2)`. |

## Outputs
None.

## Parameters
| Key | Type | Default | Range / options | Unit | What it does |
|---|---|---|---|---|---|
| `gain` | float | `1.0` | UI 0…2; engine does not clamp | × (linear) | As `stereo_speaker_output`. |
| `pan` | float | `0.0` | UI −1…1; engine clamps −1…1 | position | As `stereo_speaker_output`. |
| `width` | float | `1.0` | UI 0…2; engine clamps 0…2 | × side level | As `stereo_speaker_output`. |
| `cv_depth` | float | `1.0` | UI 0…2; engine does not clamp | knob units per CV unit | As `stereo_speaker_output`. |
| `device` | string | `""` | `""`, or a device-list label `"<host API>: <device name>"`; other text is accepted too (see Behaviour) | — | Target playback device. `""` = the main output (master bus). |

## Behaviour
- **Signal path:** identical to `stereo_speaker_output`. With `device` empty
  the sink's master-bus contribution is bit-identical to that module's.
- **Routing:** a non-empty `device` takes the sink **off** the master bus
  onto that device's own stereo bus. Routed sinks that resolve to the same
  stream — same `device` text at the same block size (for this module, always
  the engine's global block size) — sum into one bus. Each device bus is
  NaN/inf-scrubbed and clipped to ±1 on its own, like the master.
- **Hand-off:** a device bus is rendered in the normal graph pass and queued
  in a FIFO ring of 8 × the global block size (in samples) that the device
  drains on its own clock (engine §6.6). The ring starts empty — unless a
  `buffered_specific_speaker_output` / `warping_buffered_speaker_output`
  shares the stream, which primes it half full. Device runs ahead → the
  missing samples play as silence; ring overflows → the oldest queued samples
  are discarded. The device is not sample-synchronised with the main output
  (it sits a little behind and drifts slowly): fine for cue/monitor feeds,
  not for phase-locked multi-device playback.
- **`device` values:** the list offers one entry per playback-capable device
  per host API, labelled `"<tag>: <name>"` with tags `MME`, `DirectSound`,
  `WASAPI`, `ASIO`, `CoreAudio`, `ALSA`, `JACK` (other host APIs show their
  full name); WDM-KS entries are never listed. Resolution when opening:
  - a labelled entry opens exactly that host-API entry; if it is absent the
    open fails (reported);
  - a bare device name (older patches) opens its only entry or, if several
    host APIs offer it, the first of DirectSound, MME, WASAPI, CoreAudio,
    ALSA, JACK, ASIO, WDM-KS;
  - any other text is handed to the audio library's own name matching.
- **Opening:** streams open at transport Start. A device that refuses the
  block size is retried at halving sizes down to 256, then at the host's own
  choice of block; the ring stays sized for the asked block (but at least
  8192 samples on that last rung). A name that matches no device (or is
  ambiguous) fails at once, without trying smaller sizes. If nothing opens,
  this sink is silent, the status bar says why, the rest of the patch plays
  on, and the open is retried at the next stream change (engine §6.6).
- **Live changes:** changing `device` while running rebuilds only the
  affected stream (opening the new device, closing the old one if nothing
  else uses it) — a brief gap on that device, no Stop/Start. Adding or
  removing a routed sink reconciles the same way at the next graph edit.
  While stopped, changes apply at the next Start; Stop closes every stream.

## Node UI
- `device`: a dropdown filled when the node is created; its first entry is
  `""` (system default). A saved device that is not currently present stays
  listed and selected. A **Refresh** button beside it re-enumerates the list
  in place, leaves the selection alone, and reports "Refreshed audio output
  devices: N found" in the status bar.
- The other parameters use the same controls as `stereo_speaker_output`.
- No readout on the node. A block-size fallback or a failed open is named in
  the status bar once per state, e.g. `… would not open with 512-sample
  blocks - playing on 256-sample blocks instead …` or `… could not open
  '<device>' at any buffer size (<reason>) - this sink is silent`.

## Persistence
All five parameters are saved (`device` as its label text, kept even when
the device is absent). Streams, ring contents and status are runtime-only.

## Reconstruction notes
- Invariants pinned by tests: empty `device` is bit-identical to
  `stereo_speaker_output` and produces no device bus; a named device leaves
  the master silent and its bus equals the stereo-speaker result; two sinks
  on one device sum, two devices split; routed and master sinks coexist; the
  device bus is clipped; the ring is FIFO, silent on underrun, drop-oldest on
  overflow, and sample-accurate when device and render block sizes differ;
  a live `device` change rebuilds only that stream; other params never touch
  the streams; no reconcile while stopped; a failed open is skipped.
