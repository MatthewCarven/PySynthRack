# `left_speaker_output` — Left Speaker Output
> Mono sink hard-panned left: plays its input, scaled by `gain`, on the left channel only.

| Property | Value |
|---|---|
| Category | Outputs |
| Reference class | `LeftSpeakerOutput` — `src/pysynthrack/modules/output.py` |
| Reference renderer | none of its own — drained by the engine's speaker pass (`src/pysynthrack/audio/numpy_backend.py`) |
| Polyphony | Mono sink: a voice-buffer input (any slot count) is summed over its slots to one signal before output (the implicit voice sum at sinks, engine §5.4) |
| Channels | Mono in → left channel of the master bus only; contributes nothing to the right |
| Latency | None added by the module (device/driver latency is engine-wide) |
| External resources | The engine's main audio output (the shared stereo master bus) |

## What it does
Sends one mono chain to the left speaker. Pair it with `right_speaker_output`
for hard-panned stereo from two separate mono chains (e.g. the two outputs of
a stereo effect) without a stereo sink.

## Inputs
| Port | Kind | Meaning, range & units | When unpatched |
|---|---|---|---|
| `in` | audio | Signal to play, nominally ±1. | The sink contributes nothing (silence). |

## Outputs
None.

## Parameters
| Key | Type | Default | Range / options | Unit | What it does |
|---|---|---|---|---|---|
| `gain` | float | `1.0` | UI 0…2; engine does not clamp (a negative value inverts polarity) | × (linear) | Level applied to the signal before it is added to the left channel. |

## Behaviour
- Per sample: `L += gain · x`; the right channel is untouched by this sink.
- Sums with every other master-bus sink (see `speaker_output`); the summed
  bus is NaN/inf-scrubbed and hard-clipped to ±1 by the engine (engine §6.2).
- `gain` is read once per block, unsmoothed.
- Stateless; block-size independent.

## Node UI
Standard parameter control only (a 0…2 slider for `gain`).

## Persistence
`gain` is saved in the patch. No runtime state.

## Reconstruction notes
- Invariants pinned by tests: the right channel stays exactly silent; a
  Left + Right pair fed different pitches keeps them on their own sides; a
  voice-buffer source is summed and still lands left only; `gain` scales
  linearly; an unpatched sink is silent.
