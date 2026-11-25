# `speaker_output` — Speaker Output
> Mono sink: plays its input, scaled by `gain`, at full level on both channels of the main output.

| Property | Value |
|---|---|
| Category | Outputs |
| Reference class | `SpeakerOutput` — `src/pysynthrack/modules/output.py` |
| Reference renderer | none of its own — drained by the engine's speaker pass (`src/pysynthrack/audio/numpy_backend.py`) |
| Polyphony | Mono sink: a voice-buffer input (any slot count) is summed over its slots to one signal before output (the implicit voice sum at sinks, engine §5.4) |
| Channels | Mono in → the same signal on left and right of the master bus |
| Latency | None added by the module (device/driver latency is engine-wide) |
| External resources | The engine's main audio output (the shared stereo master bus) |

## What it does
The default end of a patch: whatever is patched into `in` is heard on both
speakers, dead centre. Any number of speaker-family sinks can sit in one patch;
they all add into the same stereo master bus.

## Inputs
| Port | Kind | Meaning, range & units | When unpatched |
|---|---|---|---|
| `in` | audio | Signal to play, nominally ±1. | The sink contributes nothing (silence). |

## Outputs
None.

## Parameters
| Key | Type | Default | Range / options | Unit | What it does |
|---|---|---|---|---|---|
| `gain` | float | `1.0` | UI 0…2; engine does not clamp (a negative value inverts polarity) | × (linear) | Level applied to the signal before it is added to both channels. |

## Behaviour
- Per sample: `L += gain · x` and `R += gain · x` — the full signal in each
  channel, no pan law. (The same source centred on `stereo_speaker_output`
  lands 3 dB lower per channel.)
- Every master-bus sink (this one, `left_speaker_output`,
  `right_speaker_output`, `stereo_speaker_output`, and the device-targetable
  stereo sinks while their `device` is empty) sums into one stereo bus, which
  the engine then NaN/inf-scrubs and hard-clips to ±1 as a whole — the clip
  acts on the sum, not per sink (engine §6.2, §6.6).
- `gain` is read once per block and is not smoothed: a change steps at the
  next block boundary.
- Stateless: no memory between blocks, so output is block-size independent.

## Node UI
Standard parameter control only (a 0…2 slider for `gain`).

## Persistence
`gain` is saved in the patch. No runtime state.

## Reconstruction notes
- Invariants pinned by tests: left and right are identical; a voice-buffer
  source is voice-summed; an unpatched sink is silent; `gain` scales linearly; this
  sink plus a `left_speaker_output` on the same source gives a left channel
  exactly twice the right.
