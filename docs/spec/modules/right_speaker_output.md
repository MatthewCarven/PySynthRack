# `right_speaker_output` — Right Speaker Output
> Mono sink hard-panned right: plays its input, scaled by `gain`, on the right channel only.

| Property | Value |
|---|---|
| Category | Outputs |
| Reference class | `RightSpeakerOutput` — `src/pysynthrack/modules/output.py` |
| Reference renderer | none of its own — drained by the engine's speaker pass (`src/pysynthrack/audio/numpy_backend.py`) |
| Polyphony | Mono sink: a voice-buffer input (any slot count) is summed over its slots to one signal before output (the implicit voice sum at sinks, engine §5.4) |
| Channels | Mono in → right channel of the master bus only; contributes nothing to the left |
| Latency | None added by the module (device/driver latency is engine-wide) |
| External resources | The engine's main audio output (the shared stereo master bus) |

## What it does
The mirror of `left_speaker_output`: sends one mono chain to the right
speaker. Pair the two for hard-panned stereo from two mono chains.

## Inputs
| Port | Kind | Meaning, range & units | When unpatched |
|---|---|---|---|
| `in` | audio | Signal to play, nominally ±1. | The sink contributes nothing (silence). |

## Outputs
None.

## Parameters
| Key | Type | Default | Range / options | Unit | What it does |
|---|---|---|---|---|---|
| `gain` | float | `1.0` | UI 0…2; engine does not clamp (a negative value inverts polarity) | × (linear) | Level applied to the signal before it is added to the right channel. |

## Behaviour
- Per sample: `R += gain · x`; the left channel is untouched by this sink.
- Sums with every other master-bus sink (see `speaker_output`); the summed
  bus is NaN/inf-scrubbed and hard-clipped to ±1 by the engine (engine §6.2).
- `gain` is read once per block, unsmoothed.
- Stateless; block-size independent.

## Node UI
Standard parameter control only (a 0…2 slider for `gain`).

## Persistence
`gain` is saved in the patch. No runtime state.

## Reconstruction notes
- Invariants pinned by tests: the left channel stays exactly silent; with
  `left_speaker_output` on a second source each side carries only its own
  signal.
